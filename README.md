# Aeroriver_OpenVSP_analysis
Utilização do OpenVSP e VSAERO com API do Python

###Passo a passo para criar o ambiente virtual do Python com VS Code
### **Passo 1: Criar um Ambiente Virtual no Anaconda**

O primeiro passo é criar um ambiente limpo e isolado para garantir que as dependências do OpenVSP não interfiram com outros projetos.

1. **Abra o Anaconda Navigator** [[00:35](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=35)].
2. No menu à esquerda, selecione a aba **"Environments"** [[00:39](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=39)].
3. Na parte inferior, clique no botão **"Create"** para iniciar a criação de um novo ambiente [[00:43](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=43)].
4. No campo "Name", dê um nome descritivo ao ambiente, como `open_vsp_api` [[00:47](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=47)].
5. No dropdown de pacotes, certifique-se de que "Python" está selecionado e escolha a versão **3.6**. O vídeo indica que esta é a versão compatível com a compilação do OpenVSP utilizada [[00:51](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=51)].
6. Clique em "Create" e aguarde o Anaconda baixar e configurar os pacotes necessários para o novo ambiente [[01:01](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=61)].

### **Passo 2: Abrir o Terminal do Ambiente Criado**

Todas as operações de instalação devem ser feitas *dentro* do ambiente que acabamos de criar.

1. Com o Anaconda Navigator ainda aberto, certifique-se de que o ambiente `open_vsp_api` está selecionado na lista [[02:29](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=149)].
2. Clique no ícone de "Play" (▶) ao lado do nome do ambiente e selecione **"Open Terminal"** [[02:32](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=152)]. Uma nova janela de terminal (prompt de comando ou PowerShell) será aberta, com o nome do ambiente (`open_vsp_api`) indicado no início do prompt.

### **Passo 3: Navegar até a Pasta Correta do OpenVSP**

A instalação da API é feita a partir de scripts localizados dentro da própria pasta do OpenVSP.

1. No terminal que você abriu, utilize o comando `cd` (change directory) para navegar até o diretório onde você instalou o OpenVSP [[01:29](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=89)].
2. Uma vez no diretório principal do OpenVSP, entre na subpasta `python`. O comando será `cd python` [[01:32](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=92)].
    - *Dica do vídeo:* Você pode usar o explorador de arquivos do Windows para navegar até a pasta `python`, copiar o caminho da barra de endereço e colar no terminal após o comando `cd` para ir diretamente [[02:25](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=145)].

### **Passo 4: Instalar a API**

O autor do vídeo aponta que, segundo o arquivo `README.md` na pasta `python`, existem duas maneiras de instalar, mas a recomendada (e a que funcionou) é a de "desenvolvedor".

1. No terminal, que agora deve estar no diretório `...\OpenVSP\python`, copie e cole o seguinte comando [[03:06](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=186)]:Bash
    
    `pip install -e .`
    
2. Pressione Enter para executar. O `pip` (gerenciador de pacotes do Python) irá ler os arquivos de configuração do pacote e instalar a API do OpenVSP em modo "editável", o que significa que ela está ligada diretamente a esta pasta [[03:10](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=190)].
3. Aguarde a conclusão do processo. O terminal mostrará o progresso da instalação e de quaisquer dependências necessárias [[03:19](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=199)].

### **Passo 5: Testar e Verificar a Instalação**

O passo final é rodar um script de teste fornecido com a API para garantir que tudo está funcionando corretamente.

1. Ainda no terminal, navegue até a pasta de testes com o seguinte comando (ajustando o caminho se necessário):Bash
    
    `cd openvsp\openvsp\tests`
    
    *O caminho completo a partir da raiz do OpenVSP seria `C:\OpenVSP\python\openvsp\openvsp\tests`* [[04:13](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=253)].
    
2. Execute o script de teste principal digitando [[04:29](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=269)]:Bash
    
    `python test_vsp_api.py`
    
    *(Nota: O nome do arquivo no vídeo era `test.py`, mas em versões mais recentes ele pode se chamar `test_vsp_api.py`)*.
    
3. Se a instalação foi bem-sucedida, o script irá rodar e imprimir uma longa lista de parâmetros e resultados de testes no terminal [[04:32](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=272)].
4. **Verificação final:** Navegue até a pasta de testes usando o explorador de arquivos. O script deve ter criado um novo arquivo com a extensão `.vsp3` (por exemplo, `apitest.vsp3`) [[04:53](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=293)].
5. Abra este arquivo `.vsp3` com o OpenVSP. Você deverá ver uma geometria de aeronave que foi criada inteiramente pelo script Python, confirmando que a API está 100% funcional [[05:03](http://www.youtube.com/watch?v=cKbpRRZQEMc&t=303)].

Seguindo estes passos, você terá um ambiente de desenvolvimento robusto e isolado, pronto para começar a automatizar seus projetos aeronáuticos com a API do OpenVSP.

[How to Install the OpenVSP Python APIJosé A. Rosas](http://www.youtube.com/watch?v=cKbpRRZQEMc)
