import streamlit as st
import pandas as pd
import altair as alt
from sqlalchemy import create_engine

def formatar_real(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

st.set_page_config(
    page_title="Dashboard",
    layout="wide"
)

st.title("Dashboard - Tozii Imóveis")

username = "root"
password = "Lebb248651"
host = "localhost"
port = 3306
database = "scraping_tozii"

connection_string = (
    f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
)

engine = create_engine(connection_string)


query = """
SELECT *
FROM imovel
"""

df = pd.read_sql(query, engine)


# valor numérico
df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

# remove valores nulos
df = df.dropna(subset=["valor"])

# limpeza de texto
for coluna in ["modalidade", "tipo", "bairro"]:
    df[coluna] = (
        df[coluna]
        .astype(str)
        .str.strip()
        .str.replace("\n", "", regex=False)
        .str.replace("\t", "", regex=False)
    )

# remove inválidos
invalidos = [
    "",
    " ",
    "nan",
    "None",
    "NULL",
    "null",
    "NaN"
]

df = df[~df["modalidade"].isin(invalidos)]
df = df[~df["tipo"].isin(invalidos)]
df = df[~df["bairro"].isin(invalidos)]

# padronização
df["modalidade"] = df["modalidade"].str.lower()

df["modalidade"] = df["modalidade"].replace({
    "venda": "Venda",
    "aluguel": "Aluguel"
})

# numéricos
colunas_numericas = [
    "quantidade_quartos",
    "quantidade_banheiros",
    "quantidade_vagas",
    "area_privativa",
    "area_total",
    "area_construida"
]

for coluna in colunas_numericas:
    df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

# slidebar

st.sidebar.header("🔎 Filtros")

# modalidade
modalidade = st.sidebar.multiselect(
    "Modalidade",
    options=sorted(df["modalidade"].unique()),
    default=sorted(df["modalidade"].unique())
)

# tipo
tipo = st.sidebar.multiselect(
    "Tipo do Imóvel",
    options=sorted(df["tipo"].unique()),
    default=sorted(df["tipo"].unique())
)

# bairro
bairro = st.sidebar.multiselect(
    "Bairro",
    options=sorted(df["bairro"].unique()),
    default=sorted(df["bairro"].unique())
)

# faixa de valor
valor_min = int(df["valor"].min())
valor_max = int(df["valor"].max())

faixa_valor = st.sidebar.slider(
    "Faixa de Valor",
    min_value=valor_min,
    max_value=valor_max,
    value=(valor_min, valor_max)
)

# quartos
quartos = st.sidebar.slider(
    "Quantidade mínima de quartos",
    min_value=0,
    max_value=10,
    value=0
)

# vagas
vagas = st.sidebar.slider(
    "Quantidade mínima de vagas",
    min_value=0,
    max_value=10,
    value=0
)

# banheiros
banheiros = st.sidebar.slider(
    "Quantidade mínima de banheiros",
    min_value=0,
    max_value=10,
    value=0
)

# área mínima
area_min = st.sidebar.slider(
    "Área Privativa Mínima",
    min_value=0,
    max_value=1000,
    value=0
)


# filtros

df_filtrado = df[
    (df["modalidade"].isin(modalidade)) &
    (df["tipo"].isin(tipo)) &
    (df["bairro"].isin(bairro)) &
    (df["valor"] >= faixa_valor[0]) &
    (df["valor"] <= faixa_valor[1]) &
    (df["quantidade_quartos"].fillna(0) >= quartos) &
    (df["quantidade_vagas"].fillna(0) >= vagas) &
    (df["quantidade_banheiros"].fillna(0) >= banheiros) &
    (df["area_privativa"].fillna(0) >= area_min)
]


st.subheader("📊 Indicadores Gerais")

total_imoveis = len(df_filtrado)

valor_medio = df_filtrado["valor"].mean()

valor_maximo = df_filtrado["valor"].max()

valor_minimo = df_filtrado["valor"].min()

col1, col2, col3, col4 = st.columns([1, 1.2, 1.4, 1.2])

col1.metric(
    "🏠 Total",
    f"{total_imoveis:,}".replace(",", ".")
)

col2.metric(
    "💰 Valor Médio",
    formatar_real(valor_medio)
)

col3.metric(
    "📈 Maior Valor",
    formatar_real(valor_maximo)
)

col4.metric(
    "📉 Menor Valor",
    formatar_real(valor_minimo)
)

st.divider()

st.divider()

# LINHA 1
col1, col2 = st.columns(2)

with col1:
    st.subheader("Venda x Aluguel (Volume)")
    grafico_modalidade = (
        alt.Chart(df_filtrado)
        .mark_arc(innerRadius=80)
        .encode(
            theta=alt.Theta("count():Q"),
            color=alt.Color("modalidade:N", scale=alt.Scale(range=['#5271FF', '#FF5733'])),
            tooltip=["modalidade", alt.Tooltip("count():Q", title="Total")]
        )
        .properties(height=350)
    )
    st.altair_chart(grafico_modalidade, use_container_width=True)

with col2:
    st.subheader("Média de Preço por Tipo")
    # para comparar valores
    dados_tipo = df_filtrado.groupby("tipo", as_index=False)["valor"].mean()
    grafico_tipo = (
        alt.Chart(dados_tipo)
        .mark_bar()
        .encode(
            x=alt.X("valor:Q", title="Preço Médio"),
            y=alt.Y("tipo:N", sort="-x", title="Tipo"),
            color=alt.Color("tipo:N", legend=None),
            tooltip=[alt.Tooltip("valor:Q", format=",.2f")]
        )
        .properties(height=350)
    )
    st.altair_chart(grafico_tipo, use_container_width=True)

st.divider()

st.divider()

# LINHA 2
col3, col4 = st.columns(2)

with col3:
    st.subheader("Frequência de Tipos por Bairro")
    # filtra os 10 bairros com mais anúncios
    top_10_nomes = df_filtrado['bairro'].value_counts().nlargest(10).index
    df_mix = df_filtrado[df_filtrado['bairro'].isin(top_10_nomes)]
    
    graf_mix = alt.Chart(df_mix).mark_bar().encode(
        x=alt.X("count()", stack="normalize", title="Proporção (%)"),
        y=alt.Y("bairro:N", title="Bairro", sort='-x'),
        color=alt.Color("tipo:N", title="Tipo"),
        tooltip=["bairro", "tipo", "count()"]
    ).properties(height=400)
    st.altair_chart(graf_mix, use_container_width=True)

with col4:
    st.subheader("Participação de Mercado por Bairro")
    df_bairros = df_filtrado['bairro'].value_counts().reset_index()
    df_bairros.columns = ['bairro_nome', 'total_anuncios']
    df_top_bairros = df_bairros.head(10)
    
    graf_rosca = alt.Chart(df_top_bairros).mark_arc(innerRadius=70).encode(
        theta=alt.Theta(field="total_anuncios", type="quantitative"),
        color=alt.Color(field="bairro_nome", type="nominal", title="Bairro"),
        tooltip=[
            alt.Tooltip("bairro_nome:N", title="Bairro"),
            alt.Tooltip("total_anuncios:Q", title="Qtd. Imóveis")
        ]
    ).properties(height=400)
    st.altair_chart(graf_rosca, use_container_width=True)

st.divider()

# LINHA 3
st.subheader("Preço x Área")

df_scatter = df_filtrado[df_filtrado['area_privativa'] > 0].copy()

limite_area = df_scatter['area_privativa'].quantile(0.98) 
df_scatter = df_scatter[df_scatter['area_privativa'] <= limite_area]

graf_scatter = alt.Chart(df_scatter).mark_circle(size=60).encode(
    x=alt.X("area_privativa:Q", title="Área Privativa (m²)"),
    y=alt.Y("valor:Q", title="Preço (R$)"),
    color="modalidade:N",
    shape="tipo:N",
    tooltip=["bairro", "valor", "area_privativa", "tipo"]
).properties(height=500).interactive()

st.altair_chart(graf_scatter, use_container_width=True)

# LINHA 4
col_val1, col_val2 = st.columns(2)

with col_val1:
    st.write("Dispersão de Preços")
    graf_dispensao = alt.Chart(df_filtrado).mark_tick().encode(
        x=alt.X("valor:Q", title="Valor"),
        y=alt.Y("tipo:N", title="Tipo"),
        color="modalidade:N"
    ).properties(height=300).interactive()
    st.altair_chart(graf_dispensao, use_container_width=True)

with col_val2:
    st.write("Top 10 Bairros com Mais Ofertas")
    ofertas_bairro = df_filtrado['bairro'].value_counts().reset_index().head(10)
    ofertas_bairro.columns = ['bairro', 'quantidade']
    
    graf_ofertas = alt.Chart(ofertas_bairro).mark_arc(innerRadius=50).encode(
        theta=alt.Theta("quantidade:Q"),
        color=alt.Color("bairro:N", legend=alt.Legend(title="Bairros")),
        tooltip=["bairro", "quantidade"]
    ).properties(height=300)
    st.altair_chart(graf_ofertas, use_container_width=True)

st.subheader("Base")

st.dataframe(
    df_filtrado,
    width="stretch"
)