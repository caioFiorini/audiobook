import torch
import fitz  # PyMuPDF
from TTS.api import TTS
import re
import os


PASTA_AUDIOS = "audios_finais"
ARQUIVO_PDF = "Justica.pdf" 
ARQUIVO_REF_VOZ = "voz.wav"
LINGUA = "pt"
os.makedirs(PASTA_AUDIOS, exist_ok=True)

def limpar_nome_arquivo(nome):
    """Remove caracteres inválidos para nomes de pastas/ficheiros"""
    nome_limpo = re.sub(r'[\\/:"*?<>|]+', '', nome)
    return nome_limpo.strip()

def dividir_texto_inteligente(texto, limite_ideal=200, limite_maximo=240):
    """
    Agrupa frases completas até atingir um limite seguro.
    Isso melhora a entonação pois dá contexto para a IA.
    """
    frases_brutas = re.split(r'(?<=[.!?])\s+', texto)
    
    chunks_finais = []
    chunk_atual = ""

    for frase in frases_brutas:
        frase = frase.strip()
        if not frase:
            continue
            
        tamanho_projetado = len(chunk_atual) + len(frase) + 1 
        # CENÁRIO 1: O buffer + frase cabe no limite seguro?
        if tamanho_projetado <= limite_maximo:
            if chunk_atual:
                chunk_atual += " " + frase
            else:
                chunk_atual = frase
        
        # CENÁRIO 2: Não cabe, mas a frase sozinha é GIGANTE (maior que o limite)?
        elif len(frase) > limite_maximo:
            # Se o buffer tiver coisa, salva ele antes
            if chunk_atual:
                chunks_finais.append(chunk_atual)
                chunk_atual = ""
                
            chunks_finais.append(frase) 

        # CENÁRIO 3: Não cabe, então fecha o buffer atual e começa um novo com a frase
        else:
            chunks_finais.append(chunk_atual)
            chunk_atual = frase
            
    # Adiciona o que sobrou no buffer
    if chunk_atual:
        chunks_finais.append(chunk_atual)
        
    return chunks_finais

def extrair_capitulos(nome_arquivo_pdf):
    print("--- Lendo PDF e filtrando capítulos inúteis ---")
    capitulos = []
    documento = fitz.open(nome_arquivo_pdf)
    toc = documento.get_toc() 
    
    if not toc:
        print("Aviso: PDF sem sumário.")
        return [] 

    # --- CONFIGURAÇÃO DO FILTRO ---
    # O script vai ignorar tudo até encontrar um título que contenha algo dessa lista:
    TERMOS_DE_INICIO = ["capítulo 1", "capitulo 1", "1.", "parte 1", "introdução"]
    
    comecar_a_gravar = False

    for i in range(len(toc)):
        nivel, titulo, pagina_inicio_pdf = toc[i][:3]
        
        titulo_lower = titulo.lower()

        if not comecar_a_gravar:
            # Verifica se o título atual tem algum dos termos de início
            if any(termo in titulo_lower for termo in TERMOS_DE_INICIO):
                comecar_a_gravar = True
                print(f"--> ALVO ENCONTRADO: Iniciando a partir de '{titulo}'")
            else:
                print(f"Pulando inútil: {titulo}")
                continue 

        # Daqui para baixo, o código é o padrão de extração
        pagina_inicio = pagina_inicio_pdf - 1
        
        if i + 1 < len(toc):
            pagina_fim = toc[i+1][2] - 1
        else:
            pagina_fim = len(documento)

        texto_capitulo = ""
        for pg_num in range(pagina_inicio, pagina_fim):
            pagina = documento.load_page(pg_num)
            texto_capitulo += pagina.get_text()

        texto_capitulo = re.sub(r'-\n', '', texto_capitulo)
        texto_capitulo = re.sub(r'(?<!\n)\n(?!\n)', ' ', texto_capitulo)

        capitulos.append({
            "index": i + 1,
            "titulo": limpar_nome_arquivo(titulo),
            "texto": texto_capitulo
        })
    
    print(f"\nExtração concluída. {len(capitulos)} capítulos úteis selecionados.")
    return capitulos

# --- INÍCIO DO PROGRAMA ---

# 1. Setup GPU
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Dispositivo: {device.upper()}")
if device == "cuda":
    print(f"Placa: {torch.cuda.get_device_name(0)}")

# 2. Carregar Modelo (XTTS v2 Multilíngue)
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)

# 3. Extrair Texto
caps_extraidos = extrair_capitulos(ARQUIVO_PDF)

# 4. Gerar Áudios
for cap in caps_extraidos:
    # Cria uma pasta para o capítulo: ex "audios_finais/01_Introducao"
    nome_pasta_cap = f"{cap['index']:02d}_{cap['titulo']}"
    caminho_pasta_cap = os.path.join(PASTA_AUDIOS, nome_pasta_cap)
    os.makedirs(caminho_pasta_cap, exist_ok=True)
    
    print(f"\n> A processar capítulo: {cap['titulo']}")
    
    # Divide o textão em pedaços pequenos (frases)
    frases = dividir_texto_inteligente(cap['texto'])
    
    if not frases:
        print("  (Capítulo vazio, a saltar)")
        continue

    for i, frase in enumerate(frases):
        nome_arquivo_wav = f"{i+1:03d}.wav"
        caminho_final = os.path.join(caminho_pasta_cap, nome_arquivo_wav)
        
        # Se o arquivo já existe, não gasta GPU
        if os.path.exists(caminho_final):
            continue
            
        # Filtro de segurança para lixo (ex: apenas um ponto final solto)
        if len(frase) < 2 or not any(c.isalpha() for c in frase):
            continue

        print(f"  Gerando parte {i+1}/{len(frases)} ({len(frase)} chars)...")
        
        try:
            tts.tts_to_file(
                text=frase,
                speaker_wav=ARQUIVO_REF_VOZ,
                language=LINGUA,
                file_path=caminho_final,# --- Parâmetros Extras Sugeridos ---
                split_sentences=False, # Como já dividimos a frase, dizemos para ele NÃO dividir de novo
                temperature=0.75,      # O padrão é 0.7. Aumentar um pouco dá mais "vida".
                speed=1.0              # Velocidade da fala. 1.0 é normal, <1.0 é mais devagar, >1.0 é mais rápido.
            )
        except Exception as e:
            print(f"  ERRO na parte {i+1}: {e}")
            # Se der erro de memória, limpa a cache
            if "memory" in str(e).lower():
                torch.cuda.empty_cache()

print("\n\nProcesso concluído com sucesso!")