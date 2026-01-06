import soundfile as sf
import os

def converter_mp3_para_wav(arquivo_entrada, arquivo_saida):
    if not os.path.exists(arquivo_entrada):
        print(f"Erro: Arquivo '{arquivo_entrada}' não encontrado.")
        return

    print("Convertendo...")
    
    try:
        # Lê o arquivo MP3
        # data: os dados do áudio (números)
        # samplerate: a taxa de amostragem (ex: 44100 Hz)
        data, samplerate = sf.read(arquivo_entrada)
        
        # Escreve no formato WAV
        # O formato é detectado automaticamente pela extensão .wav
        sf.write(arquivo_saida, data, samplerate)
        
        print(f"Sucesso! Salvo em: {arquivo_saida}")
        
    except RuntimeError as e:
        print(f"Erro na conversão: {e}")
        print("Dica: Verifique se o seu arquivo MP3 não está corrompido.")

if __name__ == "__main__":
    converter_mp3_para_wav("voz.mp3", "voz.wav")