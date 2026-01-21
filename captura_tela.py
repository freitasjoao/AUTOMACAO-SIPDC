from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
from datetime import datetime

# --- CONFIGURAÇÕES ---
URL = "https://sipdc.tqsnv.desenvolvimento.extracaixa/"
USUARIO = os.getenv("SIPDC_USUARIO", "")
SENHA = os.getenv("SIPDC_SENHA", "")

# Pasta raiz onde as evidências serão armazenadas.
# Pode ser um caminho absoluto (ex: r"C:\evidencias\sipdc") se preferir.
PASTA_EVIDENCIAS = os.path.join(os.path.dirname(__file__), "evidencias")

# --- FUNÇÕES ---
def criar_pasta(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def criar_pasta_lote() -> str:
    """Cria uma pasta raiz por execução (lote), para agrupar várias IDs."""
    criar_pasta(PASTA_EVIDENCIAS)
    data_hora = datetime.now().strftime('%d-%m-%Y_%H-%M-%S')
    pasta = os.path.join(PASTA_EVIDENCIAS, f"lote_{data_hora}")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def criar_pasta_execucao(valor_id: str, pasta_base: str) -> str:
    """Cria uma pasta por ID dentro do lote, no formato solicitado."""
    criar_pasta(pasta_base)
    nome_pasta = f"evidencia de teste ID {valor_id}"
    pasta = os.path.join(pasta_base, nome_pasta)
    os.makedirs(pasta, exist_ok=True)
    return pasta

def capturar_tela(driver, pasta_saida: str, nome_arquivo: str) -> str:
    criar_pasta(pasta_saida)
    caminho = os.path.join(pasta_saida, nome_arquivo)
    driver.save_screenshot(caminho)
    print(f'Screenshot salva em: {caminho}')
    return caminho


def salvar_html(driver, pasta_saida: str, nome_arquivo: str) -> str:
    criar_pasta(pasta_saida)
    caminho = os.path.join(pasta_saida, nome_arquivo)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(driver.page_source)
    print(f'HTML salvo em: {caminho}')
    return caminho


def capturar_widget_com_rolagem(
    driver,
    pasta_saida: str,
    widget_id: str,
    prefixo: str = 'evidencia_widget',
    overlap_px: int = 80,
    pausa_s: float = 0.4,
    max_frames: int = 60,
) -> list[str]:
    """Captura screenshots apenas do widget, rolando horizontalmente até o fim.

    Mantém o enquadramento vertical fixo (topo) e varre apenas a barra de rolagem
    horizontal quando existir, gerando várias imagens (left -> right).

    Gera arquivos: <prefixo>_001.png, <prefixo>_002.png, ...
    """
    criar_pasta(pasta_saida)
    widget = WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.ID, widget_id)))

    # Garante que o widget esteja visível na viewport do navegador.
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", widget)
    time.sleep(0.2)

    # Descobre qual elemento realmente faz scroll (alguns widgets usam um filho interno).
    metrics = driver.execute_script(
        """
        function findScrollable(root) {
          if (!root) return null;
          const candidates = [root, ...root.querySelectorAll('*')];
          for (const el of candidates) {
            const style = window.getComputedStyle(el);
            const overflowY = style.overflowY;
            const overflowX = style.overflowX;
            const canY = (overflowY === 'auto' || overflowY === 'scroll') && (el.scrollHeight > el.clientHeight + 1);
            const canX = (overflowX === 'auto' || overflowX === 'scroll') && (el.scrollWidth > el.clientWidth + 1);
            if (canY || canX) return el;
          }
          return root;
        }

        const root = arguments[0];
        const sc = findScrollable(root);
        return {
          foundScrollable: !!sc,
          scrollHeight: sc ? sc.scrollHeight : 0,
          clientHeight: sc ? sc.clientHeight : 0,
          scrollTop: sc ? sc.scrollTop : 0,
          scrollWidth: sc ? sc.scrollWidth : 0,
          clientWidth: sc ? sc.clientWidth : 0,
          scrollLeft: sc ? sc.scrollLeft : 0
        };
        """,
        widget,
    )

    scroll_width = int(metrics.get('scrollWidth') or 0)
    client_width = int(metrics.get('clientWidth') or 0)

    max_left = max(0, scroll_width - client_width) if client_width > 0 else 0

    # Se não houver rolagem horizontal mensurável, tira apenas uma evidência.
    if max_left <= 0:
        caminho = os.path.join(pasta_saida, f"{prefixo}_001.png")
        widget.screenshot(caminho)
        print(f"Screenshot do widget salva em: {caminho}")
        return [caminho]

    step_x = max(1, client_width - max(0, overlap_px)) if client_width > 0 else 1

    lefts: list[int] = list(range(0, max_left + 1, step_x))
    if lefts[-1] != max_left:
        lefts.append(max_left)

    caminhos: list[str] = []
    frame = 1
    for left in lefts:
        if frame > max_frames:
            return caminhos

        driver.execute_script(
            """
            function findScrollable(root) {
              if (!root) return null;
              const candidates = [root, ...root.querySelectorAll('*')];
              for (const el of candidates) {
                const style = window.getComputedStyle(el);
                const overflowY = style.overflowY;
                const overflowX = style.overflowX;
                const canY = (overflowY === 'auto' || overflowY === 'scroll') && (el.scrollHeight > el.clientHeight + 1);
                const canX = (overflowX === 'auto' || overflowX === 'scroll') && (el.scrollWidth > el.clientWidth + 1);
                if (canY || canX) return el;
              }
              return root;
            }
            const root = arguments[0];
            const l = arguments[1];
            const sc = findScrollable(root);
            if (sc) {
              // Mantém enquadramento vertical fixo no topo.
              sc.scrollTop = 0;
              sc.scrollLeft = l;
            }
            """,
            widget,
            int(left),
        )
        time.sleep(pausa_s)

        nome = f"{prefixo}_{frame:03d}.png"
        caminho = os.path.join(pasta_saida, nome)
        widget.screenshot(caminho)
        caminhos.append(caminho)
        print(f"Screenshot do widget salva em: {caminho}")
        frame += 1

    return caminhos


def clicar_sim_se_aparecer(driver, timeout_s: int = 8) -> bool:
    """Clica no botão 'Sim' caso um modal/confirm apareça após o login.

    Retorna True se clicou, False se não apareceu (ou não conseguiu clicar).
    """
    xpaths = [
        # Caso padrão: botão com texto Sim
        "//button[.//span[normalize-space(.)='Sim']]",
        "//a[.//span[normalize-space(.)='Sim']]",
        # Alguns temas/skins deixam só o span clicável
        "//span[normalize-space(.)='Sim']/ancestor::button[1]",
        "//span[normalize-space(.)='Sim']/ancestor::a[1]",
        # Variante de classes (mantém compatibilidade com o XPath antigo)
        "//span[contains(@class,'ui-button-text') and normalize-space(.)='Sim']/ancestor::button[1]",
    ]

    wait = WebDriverWait(driver, timeout_s)
    for xpath in xpaths:
        try:
            el = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
            if not el.is_displayed():
                continue
            try:
                wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
            except Exception:
                # Mesmo sem "clickable", tentamos clique via JS.
                pass

            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
            except Exception:
                pass

            try:
                el.click()
            except Exception:
                driver.execute_script("arguments[0].click();", el)

            print("Confirmação pós-login: botão 'Sim' clicado.")
            return True
        except Exception:
            continue

    print("Confirmação pós-login: botão 'Sim' não apareceu (ou não foi clicável).")
    return False


def _aguardar_pagina_consulta(driver, pasta_saida: str) -> bool:
    """Navega até a tela de consulta e retorna True em sucesso."""
    # Clica no menu 'Eventos e Dados'
    try:
        btn_eventos = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//span[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'eventos e dados')]/ancestor::a[1]",
                )
            )
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn_eventos)
        try:
            btn_eventos.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn_eventos)
    except Exception as e:
        print("Menu 'Eventos e Dados' não encontrado/acionável!", e)
        capturar_tela(driver, pasta_saida, 'evidencia_menu_eventos_nao_encontrado.png')
        salvar_html(driver, pasta_saida, 'menu_eventos_nao_encontrado.html')
        return False

    # Clica no submenu 'Consultar Eventos Monitorados'
    try:
        btn_consultar = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//a[contains(@class,'selectmenuitem')]//span[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'consultar eventos monitorados')]/ancestor::a[1]",
                )
            )
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn_consultar)
        try:
            btn_consultar.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn_consultar)
    except Exception as e:
        print("Submenu 'Consultar Eventos Monitorados' não encontrado/acionável!", e)
        capturar_tela(driver, pasta_saida, 'evidencia_submenu_consultar_nao_encontrado.png')
        salvar_html(driver, pasta_saida, 'submenu_consultar_nao_encontrado.html')
        return False

    # Clica no label 'Selecione o tipo de evento'
    try:
        label_tipo_evento = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "principalForm:tipoEvento_label"))
        )
        label_tipo_evento.click()
        time.sleep(0.8)
    except Exception as e:
        print("Label 'Selecione o tipo de evento' não encontrado!", e)
        return False

    # Seleciona a opção 'Transação Financeira'
    try:
        opcao_transacao = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "principalForm:tipoEvento_10"))
        )
        opcao_transacao.click()
        time.sleep(0.8)
    except Exception as e:
        print("Opção 'Transação Financeira' não encontrada!", e)
        return False

    return True


def _processar_id(driver, valor_id: str, valor_numero: str, pasta_execucao: str) -> None:
    """Executa a busca para um ID e coleta evidências na pasta do ID."""
    print(f"\n--- Processando ID: {valor_id} ---")

    # Tenta manter a tela em um estado previsível entre iterações do lote.
    try:
        driver.execute_script("window.scrollTo(0, 0);")
    except Exception:
        pass

    # Preenche campo de Identificação da Transação Financeira do SIA
    try:
        campo_string = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable(
                (
                    By.ID,
                    "principalForm:dynaFormFilterEvents:dynaFormFilterEvents:r3c2p4reg:dfcString",
                )
            )
        )
        # Evita "click intercepted" por barras fixas/topbar: centraliza e foca.
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", campo_string)
        time.sleep(0.2)
        try:
            campo_string.click()
        except Exception:
            driver.execute_script("arguments[0].click();", campo_string)

        try:
            driver.execute_script("arguments[0].focus();", campo_string)
        except Exception:
            pass

        campo_string.send_keys(Keys.CONTROL, "a")
        campo_string.send_keys(Keys.BACKSPACE)
        campo_string.send_keys(valor_id)
    except Exception as e:
        print("Campo de string não encontrado!", e)
        capturar_tela(driver, pasta_execucao, 'evidencia_campo_id_erro.png')
        salvar_html(driver, pasta_execucao, 'campo_id_erro.html')
        return

    # Clica no checkbox (Idade)
    try:
        chk_idade_input = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located(
                (
                    By.ID,
                    "principalForm:dynaFormFilterEvents:dynaFormFilterEvents:r5c2p6reg:j_idt155_input",
                )
            )
        )

        chk_box = chk_idade_input.find_element(
            By.XPATH,
            "./ancestor::div[contains(@class,'ui-chkbox')][1]//div[contains(@class,'ui-chkbox-box')]",
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", chk_box)

        # Só marca se ainda não estiver marcado
        is_checked = "ui-state-active" in (chk_box.get_attribute("class") or "")
        if not is_checked:
            try:
                chk_box.click()
            except Exception:
                driver.execute_script("arguments[0].click();", chk_box)

        WebDriverWait(driver, 20).until(
            lambda d: d.find_elements(
                By.XPATH,
                "//*[@id='principalForm:dynaFormFilterEvents:dynaFormFilterEvents:r5c2p6reg:dfcDateRangeOrAge']//*[self::input or self::textarea][contains(@id,'dfcDateRangeOrAgeAge')]",
            )
        )
    except Exception as e:
        print("Checkbox não encontrado!", e)
        capturar_tela(driver, pasta_execucao, 'evidencia_checkbox_idade_erro.png')
        salvar_html(driver, pasta_execucao, 'checkbox_idade_erro.html')
        return

    # Preenche campo de número (idade)
    try:
        try:
            campo_numero = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable(
                    (
                        By.XPATH,
                        "//*[@id='principalForm:dynaFormFilterEvents:dynaFormFilterEvents:r5c2p6reg:dfcDateRangeOrAge']//*[self::input or self::textarea][contains(@id,'dfcDateRangeOrAgeAge')]",
                    )
                )
            )
        except Exception:
            campo_numero = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable(
                    (
                        By.XPATH,
                        "//*[self::input or self::textarea][contains(@id,'dfcDateRangeOrAgeAge') and not(@type='hidden')]",
                    )
                )
            )
        campo_numero.click()
        campo_numero.send_keys(Keys.CONTROL, "a")
        campo_numero.send_keys(Keys.BACKSPACE)
        campo_numero.send_keys(valor_numero)
        time.sleep(0.3)
    except Exception as e:
        print("Campo de número não encontrado!", e)
        capturar_tela(driver, pasta_execucao, 'evidencia_campo_numero_erro.png')
        salvar_html(driver, pasta_execucao, 'campo_numero_erro.html')
        return

    # Clica no botão 'Buscar'
    try:
        btn_buscar = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[normalize-space(.)='Buscar']/ancestor::button[1]")
            )
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn_buscar)
        try:
            btn_buscar.click()
        except Exception:
            driver.execute_script("arguments[0].click();", btn_buscar)

        # Aguarda o painel/tabela de resultados aparecer.
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.ID, "principalForm:j_idt900"))
        )
        time.sleep(0.6)
    except Exception as e:
        print("Botão 'Buscar' não encontrado/acionável!", e)
        capturar_tela(driver, pasta_execucao, 'evidencia_buscar_erro.png')
        salvar_html(driver, pasta_execucao, 'buscar_erro.html')
        return

    # Captura apenas o widget com rolagem (horizontal), gerando várias imagens até o fim.
    try:
        capturar_widget_com_rolagem(
            driver,
            pasta_execucao,
            widget_id="principalForm:j_idt900",
            prefixo="evidencia_widget",
        )
    except Exception as e:
        print("Falha ao capturar evidência do widget.", e)
        capturar_tela(driver, pasta_execucao, 'evidencia_widget_erro.png')
        salvar_html(driver, pasta_execucao, 'widget_erro.html')


def run_lote(
    ids: list[str],
    valor_numero: str,
    usuario: str | None = None,
    senha: str | None = None,
) -> str:
    """Executa o lote (lista de IDs) em uma única sessão do Selenium.

    Retorna o caminho da pasta do lote criada em ./evidencias.
    """
    ids = [i.strip() for i in (ids or []) if i and i.strip()]
    if not ids:
        raise ValueError("Lista de IDs vazia")

    usuario_final = usuario if usuario is not None and usuario.strip() else USUARIO
    senha_final = senha if senha is not None and senha.strip() else SENHA
    if not usuario_final or not senha_final:
        raise ValueError("Usuário e senha são obrigatórios")

    pasta_lote = criar_pasta_lote()
    print(f"Pasta do lote: {pasta_lote}")
    print(f"IDs a processar ({len(ids)}): {', '.join(ids)}")

    options = Options()
    options.add_argument('--start-maximized')
    driver = webdriver.Chrome(options=options)
    try:
        try:
            driver.get(URL)
            time.sleep(2)  # Aguarda a página carregar
        except Exception as e:
            print("Falha ao acessar a URL. Verifique VPN/DNS/URL:", URL)
            print("Detalhes:", e)
            capturar_tela(driver, pasta_lote, 'evidencia_erro.png')
            return pasta_lote

        # Preenche usuário e senha
        driver.find_element(By.ID, "j_username").send_keys(usuario_final)
        driver.find_element(By.ID, "j_password").send_keys(senha_final)

        # Clica no botão de login (busca pelo texto 'Entrar')
        botoes = driver.find_elements(By.XPATH, "//span[contains(text(), 'Entrar')]")
        if botoes:
            botoes[0].click()
        else:
            print("Botão 'Entrar' não encontrado!")

        # Após o login, pode abrir uma confirmação com o botão "Sim".
        try:
            clicar_sim_se_aparecer(driver, timeout_s=8)
        except Exception:
            pass

        # Aguarda o login concluir (tela principal carregada)
        try:
            WebDriverWait(driver, 20).until(lambda d: "/faces/restricted/" in (d.current_url or ""))
        except Exception:
            try:
                print("Login não chegou na área restrita.")
                print("URL atual:", driver.current_url)
                print("Título:", driver.title)
            except Exception:
                pass

            capturar_tela(driver, pasta_lote, 'evidencia_pos_login_erro.png')
            salvar_html(driver, pasta_lote, 'pos_login.html')
            return pasta_lote

        if not _aguardar_pagina_consulta(driver, pasta_lote):
            return pasta_lote

        for valor_id in ids:
            pasta_execucao = criar_pasta_execucao(valor_id, pasta_lote)
            _processar_id(driver, valor_id, str(valor_numero), pasta_execucao)

        return pasta_lote
    finally:
        try:
            driver.quit()
        except Exception:
            pass
