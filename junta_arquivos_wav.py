import wave
import os

pasta_script = os.path.abspath('./audios_finais/06_CAPÍTULO 1  Fazendo a coisa certa')
os.chdir(pasta_script)
print(f"Lendo arquivos da pasta: {pasta_script}")

arquivos = [f for f in os.listdir(pasta_script) if f.endswith('.wav')]
arquivos.sort() 

saida_nome = "final_nativo.wav"

if saida_nome in arquivos:
    arquivos.remove(saida_nome)

if not arquivos:
    print("Nenhum arquivo .wav encontrado!")
    exit()

data = []

# Pega os parâmetros do primeiro arquivo (Taxa de amostragem, canais, etc)
# Todos os arquivos DEVEM ter o mesmo formato para isso funcionar sem o FFmpeg.
with wave.open(arquivos[0], 'rb') as w:
    params = w.getparams()

for arquivo in arquivos:
    print(f"Processando: {arquivo}")
    try:
        with wave.open(arquivo, 'rb') as w:
            if w.getparams()[:3] != params[:3]: # Compara canais, sample width e frame rate
                print(f"AVISO: {arquivo} tem formato diferente. O áudio pode ficar estranho.")
            
            data.append([w.getparams(), w.readframes(w.getnframes())])
    except Exception as e:
        print(f"Erro ao ler {arquivo}: {e}")

print("Salvando arquivo final...")
with wave.open(saida_nome, 'wb') as output:
    output.setparams(data[0][0]) # Usa os parâmetros do primeiro áudio
    for i in range(len(data)):
        output.writeframes(data[i][1])

print(f"Sucesso! Arquivo gerado: {saida_nome}")