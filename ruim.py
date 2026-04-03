import time
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from sqlalchemy import create_engine, Table, Column, Integer, String, MetaData, insert, Float, Text
from sqlalchemy.exc import IntegrityError

username = "root"
password = "Lebb248651"
host = "localhost"
port = 3306
database = "scraping_tozii"

connection_string = f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
engine = create_engine(connection_string)
metadata = MetaData()

imoveis = Table(
    "imovel", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("codigo", String(50), unique=True),
    Column("descricao", Text),
    Column("valor", Float),
    Column("tipo", String(50)),
    Column("modalidade", String(50)),
    Column("bairro", String(100)),
    Column("area_privativa", Float),
    Column("area_total", Float),
    Column("area_construida", Float),
    Column("quantidade_quartos", Integer),
    Column("quantidade_suites", Integer),
    Column("quantidade_banheiros", Integer),
    Column("quantidade_vagas", Integer),
)

metadata.create_all(engine)


def persistir_dados(**dados):
    with engine.begin() as conexao:
        try:
            valor_str = str(dados.get("valor", "0"))
            valor_limpo = re.sub(r'[^\d,]', '', valor_str).replace(',', '.')
            dados["valor"] = float(valor_limpo) if valor_limpo else 0.0

            comando = insert(imoveis).values(dados)
            conexao.execute(comando)
            print(f"[OK] Salvo no banco: Cód {dados['codigo']} | {dados['tipo']} | R$ {dados['valor']}")

        except IntegrityError:
            print(f"[ERRO] Já existe no banco: Cód {dados['codigo']}")
        except Exception as e:
            print(f"[ERRO] Erro ao salvar o código {dados.get('codigo')}: {e}")


def extrair_numero(texto):
    if not texto or "hidden" in texto.lower(): 
        return None
    match = re.search(r'[\d,\.]+', texto)
    if match:
        num_str = match.group().replace('.', '').replace(',', '.')
        try: return float(num_str)
        except: return None
    return None

def pegar_texto_css(elemento_pai, seletor_css):

    try:
        elemento = elemento_pai.find_element(By.CSS_SELECTOR, seletor_css)
        return elemento.text.strip()
    except NoSuchElementException:
        return ""
    except Exception as e:
        print(f"[ERRO]Erro ao tentar ler o {seletor_css}: {e}")
        return ""

def extrair_dados_do_card(card, finalidade):
    try:
        # dds básicos
        codigo_bruto = pegar_texto_css(card, ".btn-sm.btn1.fixed-top-left")
        codigo = codigo_bruto.replace("Cód:", "").replace("Ref.:", "").strip()
        
        # caso o cód n esteja visível, puxa do data-id do card
        if not codigo:
            codigo = card.get_attribute("data-id")
            
        # se mesmo assim n tiver cód, descartamos o card
        if not codigo: return

        preco = pegar_texto_css(card, ".valor")
        descricao = pegar_texto_css(card, ".desc")
        bairro = pegar_texto_css(card, ".text-truncate strong")
        tipo = pegar_texto_css(card, ".cat .flex-fill")

        carac = {
            "quartos": None, "suites": None, "banheiros": None, "vagas": None,
            "privativa": None, "total": None, "construida": None
        }

        icones = card.find_elements(By.CSS_SELECTOR, ".infos .flex-fill")
        for icone in icones:
            classes = icone.get_attribute("class").lower()
            texto_visivel = icone.text.strip().lower()
            
            # se a div tem a classe 'hidden'/texto 'hidden', significa q a info n existe
            if "hidden" in classes or "hidden" in texto_visivel:
                continue

            titulo = icone.get_attribute("data-original-title")
            if not titulo:
                titulo = icone.get_attribute("title")
            if not titulo:
                continue
                
            titulo = titulo.lower()

            if "dorm" in titulo or "quarto" in titulo: carac["quartos"] = extrair_numero(texto_visivel)
            elif "suíte" in titulo: carac["suites"] = extrair_numero(texto_visivel)
            elif "banheiro" in titulo: carac["banheiros"] = extrair_numero(texto_visivel)
            elif "vaga" in titulo: carac["vagas"] = extrair_numero(texto_visivel)
            elif "privativa" in titulo: carac["privativa"] = extrair_numero(texto_visivel)
            elif "total" in titulo: carac["total"] = extrair_numero(texto_visivel)
            elif "construída" in titulo: carac["construida"] = extrair_numero(texto_visivel)

        persistir_dados(
            codigo=codigo,
            descricao=descricao,
            valor=preco,
            tipo=tipo,
            modalidade="Venda" if finalidade == "venda" else "Aluguel",
            bairro=bairro,
            area_privativa=carac["privativa"],
            area_total=carac["total"],
            area_construida=carac["construida"],
            quantidade_quartos=carac["quartos"],
            quantidade_suites=carac["suites"],
            quantidade_banheiros=carac["banheiros"],
            quantidade_vagas=carac["vagas"]
        )
    except Exception as e:
        print(f"[ERRO] Erro imprevisto ao extrair o card: {e}")

def coletar_todas_paginas(driver, finalidade):
    url_base = f"https://www.toziimoveis.com.br/imoveis?finalidade={finalidade}"
    print(f"\nAcessando: {url_base}")

    pagina = 1

    while True:
        url = f"{url_base}&pg={pagina}"
        print(f"\n--- Extraindo Página {pagina} ---")

        driver.get(url)

        try:
            # espera até aparecer pelo menos 1
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".imovelbox"))
            )
        except:
            print(f"\n>>> Timeout na página {pagina}. Possível fim ou erro de carregamento.")
            break

        cards = driver.find_elements(By.CSS_SELECTOR, ".imovelbox")

        if len(cards) == 0:
            print(f"\n>>> Nenhum imóvel encontrado na página {pagina}. Encerrando.")
            break

        print(f"Encontrados {len(cards)} cards na tela. Lendo dados...")

        for card in cards:
            extrair_dados_do_card(card, finalidade)

        pagina += 1


if __name__ == "__main__":
    print("Iniciando Scraping...")
    
    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(options=options)

    try:
        coletar_todas_paginas(driver, "venda")
        coletar_todas_paginas(driver, "aluguel")
    finally:
        print("\nScraping finalizado.")
        driver.quit()