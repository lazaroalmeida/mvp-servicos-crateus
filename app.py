import os
import re
import sqlite3
from datetime import datetime
from urllib.parse import quote
from flask import Flask, render_template_string, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "mvp_crateus_chave_secreta"

# Configurações principais
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "mvp_crateus.db")
SENHA_EQUIPE = "crateus2026"  # Senha usada para excluir prestadores


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prestadores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            whatsapp TEXT NOT NULL,
            categoria TEXT NOT NULL,
            faixa_preco TEXT NOT NULL,
            disponibilidade TEXT NOT NULL,
            bairro TEXT,
            descricao TEXT,
            consentimento_lgpd INTEGER NOT NULL DEFAULT 1,
            criado_em TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cliques_whatsapp (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prestador_id INTEGER NOT NULL,
            categoria TEXT NOT NULL,
            clicado_em TEXT NOT NULL,
            FOREIGN KEY (prestador_id) REFERENCES prestadores (id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visitas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visitado_em TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def formatar_whatsapp(numero):
    digitos = re.sub(r"\D", "", numero)
    if len(digitos) in (10, 11):
        digitos = "55" + digitos
    return digitos


# ==================== TEMPLATES HTML ====================

BASE_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Serviços Rápidos Crateús - MVP</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-800 min-h-screen flex flex-col">

    <!-- Cabeçalho -->
    <header class="bg-indigo-700 text-white shadow-md">
        <div class="max-w-5xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-center justify-between gap-3">
            <a href="{{ url_for('index') }}" class="text-xl font-bold tracking-tight hover:text-indigo-100 transition">
                ⚡ Serviços Rápidos Crateús
            </a>

            <div class="flex flex-wrap items-center justify-center gap-2">
                <a href="{{ url_for('index') }}"
                   class="bg-indigo-800 hover:bg-indigo-900 text-white font-semibold text-sm px-3 py-2 rounded-lg border border-indigo-600 transition">
                    🏠 Início
                </a>
                <a href="{{ url_for('cadastrar') }}"
                   class="bg-white text-indigo-700 hover:bg-indigo-50 font-semibold text-sm px-4 py-2 rounded-lg shadow-sm transition">
                    + Cadastrar Prestador
                </a>
                <a href="{{ url_for('metricas') }}"
                   class="bg-indigo-800 hover:bg-indigo-900 text-indigo-100 text-xs px-3 py-2 rounded-lg border border-indigo-600 transition">
                    📊 Métricas MVP
                </a>
            </div>
        </div>
    </header>

    <!-- Mensagens de feedback -->
    <div class="max-w-5xl w-full mx-auto px-4 mt-4">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="mb-3 px-4 py-3 rounded-lg text-sm font-medium border
                        {% if category == 'error' %}
                            bg-red-50 text-red-700 border-red-200
                        {% else %}
                            bg-emerald-50 text-emerald-700 border-emerald-200
                        {% endif %}">
                        {{ message }}
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}
    </div>

    <!-- Conteúdo principal -->
    <main class="max-w-5xl w-full mx-auto px-4 py-6 flex-1">
        {{ content | safe }}
    </main>

    <!-- Rodapé -->
    <footer class="bg-white border-t border-slate-200 mt-10">
        <div class="max-w-5xl mx-auto px-4 py-4 text-center text-xs text-slate-500">
            MVP Acadêmico — ADS / Faculdade Princesa do Oeste (Crateús-CE) • Contato direto via WhatsApp, sem intermediários.
        </div>
    </footer>

</body>
</html>
"""

INDEX_CONTENT = """
<div class="mb-6">
    <h1 class="text-2xl font-bold text-slate-900">Encontre serviços rápidos em Crateús</h1>
    <p class="text-sm text-slate-600 mt-1">
        Fale diretamente com babás e motoristas de frete/entrega pelo WhatsApp, sem precisar criar conta.
    </p>
</div>

<!-- Filtros -->
<div class="flex flex-wrap gap-2 mb-6">
    <a href="{{ url_for('index') }}"
       class="px-4 py-2 rounded-full text-sm font-medium transition
       {% if not categoria_atual %}bg-indigo-600 text-white{% else %}bg-white text-slate-700 border border-slate-200 hover:bg-slate-100{% endif %}">
        Todos ({{ total_geral }})
    </a>
    <a href="{{ url_for('index', categoria='Babá') }}"
       class="px-4 py-2 rounded-full text-sm font-medium transition
       {% if categoria_atual == 'Babá' %}bg-indigo-600 text-white{% else %}bg-white text-slate-700 border border-slate-200 hover:bg-slate-100{% endif %}">
        👶 Babás
    </a>
    <a href="{{ url_for('index', categoria='Frete / Entrega') }}"
       class="px-4 py-2 rounded-full text-sm font-medium transition
       {% if categoria_atual == 'Frete / Entrega' %}bg-indigo-600 text-white{% else %}bg-white text-slate-700 border border-slate-200 hover:bg-slate-100{% endif %}">
        🚚 Fretes e Entregas
    </a>
</div>

<!-- Lista de Prestadores -->
{% if prestadores %}
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {% for p in prestadores %}
            <div class="bg-white rounded-xl shadow-sm border border-slate-200 p-5 flex flex-col justify-between">
                <div>
                    <div class="flex items-center justify-between gap-2 mb-2">
                        <span class="text-xs font-semibold px-2.5 py-1 rounded-full
                            {% if p['categoria'] == 'Babá' %}
                                bg-pink-100 text-pink-700
                            {% else %}
                                bg-amber-100 text-amber-800
                            {% endif %}">
                            {{ p['categoria'] }}
                        </span>
                        {% if p['bairro'] %}
                            <span class="text-xs text-slate-500">📍 {{ p['bairro'] }}</span>
                        {% endif %}
                    </div>

                    <h2 class="text-lg font-bold text-slate-900">{{ p['nome'] }}</h2>

                    <div class="mt-3 space-y-1.5 text-sm text-slate-600">
                        <p><strong class="text-slate-800">💰 Preço:</strong> {{ p['faixa_preco'] }}</p>
                        <p><strong class="text-slate-800">🕒 Disponibilidade:</strong> {{ p['disponibilidade'] }}</p>
                        {% if p['descricao'] %}
                            <p class="text-xs text-slate-500 pt-1">{{ p['descricao'] }}</p>
                        {% endif %}
                    </div>
                </div>

                <div class="mt-5">
                    <a href="{{ url_for('contatar', id=p['id']) }}" target="_blank"
                       class="block w-full text-center bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm py-2.5 rounded-lg shadow-sm transition">
                        💬 Chamar no WhatsApp
                    </a>

                    <form action="{{ url_for('excluir', id=p['id']) }}" method="POST"
                          onsubmit="var s = prompt('Digite a senha da equipe para excluir este prestador:'); if (!s) return false; this.senha.value = s; return true;"
                          class="mt-2">
                        <input type="hidden" name="senha" value="">
                        <button type="submit"
                                class="w-full text-xs text-red-600 hover:text-red-800 hover:bg-red-50 py-1.5 rounded-lg border border-red-200 transition">
                            🗑️ Excluir (Equipe)
                        </button>
                    </form>
                </div>
            </div>
        {% endfor %}
    </div>
{% else %}
    <div class="bg-white rounded-xl border border-slate-200 p-8 text-center">
        <p class="text-slate-600 mb-3">Nenhum prestador cadastrado nesta categoria ainda.</p>
        <a href="{{ url_for('cadastrar') }}"
           class="inline-block bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold px-4 py-2 rounded-lg transition">
            + Cadastrar primeiro prestador
        </a>
    </div>
{% endif %}
"""

CADASTRAR_CONTENT = """
<div class="max-w-xl mx-auto bg-white rounded-xl shadow-sm border border-slate-200 p-6">
    <h1 class="text-xl font-bold text-slate-900 mb-1">Cadastrar Prestador de Serviço</h1>
    <p class="text-sm text-slate-600 mb-5">
        Preencha os dados abaixo para aparecer gratuitamente na vitrine de Crateús.
    </p>

    <form method="POST" class="space-y-4">
        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Nome completo ou apelido *</label>
            <input type="text" name="nome" required placeholder="Ex: Maria Silva ou João Fretes"
                   class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
        </div>

        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">WhatsApp com DDD *</label>
            <input type="tel" name="whatsapp" required placeholder="Ex: (88) 99999-9999"
                   class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
        </div>

        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Categoria *</label>
            <select name="categoria" required
                    class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500">
                <option value="">Selecione...</option>
                <option value="Babá">Babá</option>
                <option value="Frete / Entrega">Frete / Entrega</option>
            </select>
        </div>

        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Faixa de preço *</label>
            <input type="text" name="faixa_preco" required placeholder="Ex: R$ 60/diária ou A partir de R$ 20"
                   class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
        </div>

        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Disponibilidade *</label>
            <input type="text" name="disponibilidade" required placeholder="Ex: Segunda a Sábado, manhã e tarde"
                   class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
        </div>

        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Bairro / Região (opcional)</label>
            <input type="text" name="bairro" placeholder="Ex: Centro, Venâncios, Fátima I..."
                   class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
        </div>

        <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Observações rápidas (opcional)</label>
            <textarea name="descricao" rows="2" placeholder="Ex: Experiência com recém-nascidos / Tenho carrocinha e moto"
                      class="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"></textarea>
        </div>

        <!-- Consentimento LGPD -->
        <div class="bg-slate-50 border border-slate-200 rounded-lg p-3">
            <label class="flex items-start gap-2.5 text-xs text-slate-600 cursor-pointer">
                <input type="checkbox" name="lgpd" value="1" required class="mt-0.5 rounded text-indigo-600">
                <span>
                    Autorizo a exibição pública do meu nome, serviço e número de WhatsApp nesta vitrine acadêmica (LGPD - Lei nº 13.709/2018), ciente de que posso solicitar a exclusão dos meus dados a qualquer momento.
                </span>
            </label>
        </div>

        <button type="submit"
                class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm py-2.5 rounded-lg shadow-sm transition">
            Salvar Prestador
        </button>
    </form>
</div>
"""

METRICAS_CONTENT = """
<div class="mb-6">
    <h1 class="text-2xl font-bold text-slate-900">📊 Métricas de Validação do MVP</h1>
    <p class="text-sm text-slate-600 mt-1">
        Acompanhamento em tempo real dos indicadores definidos no escopo do projeto.
    </p>
</div>

<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
    <div class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-medium text-slate-500 uppercase">Prestadores Cadastrados</p>
        <p class="text-3xl font-bold text-indigo-700 mt-1">{{ total_prestadores }}</p>
    </div>

    <div class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-medium text-slate-500 uppercase">Visitas na Vitrine</p>
        <p class="text-3xl font-bold text-slate-800 mt-1">{{ total_visitas }}</p>
    </div>

    <div class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-medium text-slate-500 uppercase">Cliques no WhatsApp</p>
        <p class="text-3xl font-bold text-emerald-600 mt-1">{{ total_cliques }}</p>
    </div>

    <div class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <p class="text-xs font-medium text-slate-500 uppercase">Taxa de Conversão</p>
        <p class="text-3xl font-bold text-amber-600 mt-1">{{ taxa_conversao }}%</p>
    </div>
</div>

<div class="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
    <h2 class="text-base font-bold text-slate-900 mb-3">Cliques por Categoria</h2>
    {% if cliques_por_categoria %}
        <div class="space-y-2">
            {% for item in cliques_por_categoria %}
                <div class="flex items-center justify-between text-sm py-2 border-b border-slate-100 last:border-0">
                    <span class="font-medium text-slate-700">{{ item['categoria'] }}</span>
                    <span class="font-bold text-indigo-700">{{ item['total'] }} cliques</span>
                </div>
            {% endfor %}
        </div>
    {% else %}
        <p class="text-sm text-slate-500">Nenhum clique no WhatsApp registrado ainda.</p>
    {% endif %}
</div>
"""


# ==================== ROTAS ====================

@app.route("/")
def index():
    categoria = request.args.get("categoria", "").strip()
    conn = get_db_connection()

    # Registra visita na página inicial
    conn.execute(
        "INSERT INTO visitas (visitado_em) VALUES (?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),)
    )
    conn.commit()

    total_geral = conn.execute("SELECT COUNT(*) FROM prestadores").fetchone()[0]

    if categoria:
        prestadores = conn.execute(
            "SELECT * FROM prestadores WHERE categoria = ? ORDER BY id DESC",
            (categoria,)
        ).fetchall()
    else:
        prestadores = conn.execute(
            "SELECT * FROM prestadores ORDER BY id DESC"
        ).fetchall()

    conn.close()

    inner_html = render_template_string(
        INDEX_CONTENT,
        prestadores=prestadores,
        categoria_atual=categoria,
        total_geral=total_geral
    )
    return render_template_string(BASE_HTML, content=inner_html)


@app.route("/cadastrar", methods=["GET", "POST"])
def cadastrar():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        whatsapp = request.form.get("whatsapp", "").strip()
        categoria = request.form.get("categoria", "").strip()
        faixa_preco = request.form.get("faixa_preco", "").strip()
        disponibilidade = request.form.get("disponibilidade", "").strip()
        bairro = request.form.get("bairro", "").strip()
        descricao = request.form.get("descricao", "").strip()
        lgpd = request.form.get("lgpd")

        if not all([nome, whatsapp, categoria, faixa_preco, disponibilidade, lgpd]):
            flash("Preencha todos os campos obrigatórios e aceite o termo LGPD.", "error")
            return redirect(url_for("cadastrar"))

        conn = get_db_connection()
        conn.execute("""
            INSERT INTO prestadores
            (nome, whatsapp, categoria, faixa_preco, disponibilidade, bairro, descricao, consentimento_lgpd, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """, (
            nome,
            whatsapp,
            categoria,
            faixa_preco,
            disponibilidade,
            bairro,
            descricao,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()
        conn.close()

        flash("Prestador cadastrado com sucesso na vitrine!", "success")
        return redirect(url_for("index"))

    inner_html = render_template_string(CADASTRAR_CONTENT)
    return render_template_string(BASE_HTML, content=inner_html)


@app.route("/contatar/<int:id>")
def contatar(id):
    conn = get_db_connection()
    prestador = conn.execute("SELECT * FROM prestadores WHERE id = ?", (id,)).fetchone()

    if not prestador:
        conn.close()
        flash("Prestador não encontrado.", "error")
        return redirect(url_for("index"))

    # Registra o clique para as métricas do MVP
    conn.execute(
        "INSERT INTO cliques_whatsapp (prestador_id, categoria, clicado_em) VALUES (?, ?, ?)",
        (prestador["id"], prestador["categoria"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()

    numero_limpo = formatar_whatsapp(prestador["whatsapp"])
    mensagem = f"Olá {prestador['nome']}, vi seu anúncio de {prestador['categoria']} no Serviços Rápidos Crateús e gostaria de saber mais!"
    link_whatsapp = f"https://wa.me/{numero_limpo}?text={quote(mensagem)}"

    return redirect(link_whatsapp)


@app.route("/excluir/<int:id>", methods=["POST"])
def excluir(id):
    senha_digitada = request.form.get("senha", "")
    if senha_digitada != SENHA_EQUIPE:
        flash("Senha incorreta! Apenas a equipe pode excluir prestadores.", "error")
        return redirect(url_for("index"))

    conn = get_db_connection()
    conn.execute("DELETE FROM prestadores WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    flash("Prestador excluído com sucesso!", "success")
    return redirect(url_for("index"))


@app.route("/metricas")
def metricas():
    conn = get_db_connection()
    total_prestadores = conn.execute("SELECT COUNT(*) FROM prestadores").fetchone()[0]
    total_visitas = conn.execute("SELECT COUNT(*) FROM visitas").fetchone()[0]
    total_cliques = conn.execute("SELECT COUNT(*) FROM cliques_whatsapp").fetchone()[0]

    cliques_por_categoria = conn.execute("""
        SELECT categoria, COUNT(*) as total
        FROM cliques_whatsapp
        GROUP BY categoria
        ORDER BY total DESC
    """).fetchall()
    conn.close()

    taxa_conversao = round((total_cliques / total_visitas) * 100, 1) if total_visitas > 0 else 0.0

    inner_html = render_template_string(
        METRICAS_CONTENT,
        total_prestadores=total_prestadores,
        total_visitas=total_visitas,
        total_cliques=total_cliques,
        taxa_conversao=taxa_conversao,
        cliques_por_categoria=cliques_por_categoria
    )
    return render_template_string(BASE_HTML, content=inner_html)


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)