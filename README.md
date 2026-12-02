# Modelagem_Blender-Paradise

Laboratório de estudos com Codex, MCP e Blender. O primeiro estudo passa pela criação de dois personagens, pela exportação em glTF e pela inspeção no navegador.

## Abrir a galeria

Abra `galeria/index.html` com dois cliques no Explorador de Arquivos. O HTML inclui o visualizador, os modelos e os arquivos para baixar. Você pode copiar apenas esse arquivo: ele funciona offline, com o Blender fechado.

Selecione Victor Viana ou Severino, arraste o modelo para mudar o ângulo e use a roda do mouse ou a pinça para aproximar. Com o Severino selecionado, escolha um movimento no menu **Animação** ou ligue **Animações aleatórias**.

O painel **Acervo** organiza os arquivos em **Personagens**, **Cenários** e **Elementos**. Use **Inserir** para abrir um GLB local em uma dessas categorias. Ao abrir um cenário, use **Personagens no cenário** para adicionar um ou mais personagens. Para mover um personagem, clique em **Posicionar** e depois no piso. Os arquivos importados e as composições ficam disponíveis enquanto a página estiver aberta.

Em **Cenários**, abra **Sala de TI** para explorar a reconstituição aproximada a partir do vídeo e das fotos. Ao girar a câmera, a parede do lado da câmera some junto com seus objetos fixos. Na vista superior, as quatro paredes aparecem. A ferramenta MCP `gerar_cenario` regenera os arquivos editável, web e de prévia em `galeria/modelos/cenarios/sala-ti/`.

A galeria exibe o `severino-galeria.glb`, derivado do `severino-animado.glb` fornecido do projeto `UNIMED_Severino-Assistente`. Rode `python blender/corrigir_visor.py` para recriar a correção da sobrancelha. O GLB mantém os clipes originais; a respiração, piscadas, coolers, passos, salto e novas expressões são animados pelo visualizador. O download editável é o `severino-v2.blend` original. A ferramenta MCP regenera a versão procedural do estudo em `severino.glb` e `severino.blend`.

Para reconstruir o HTML após editar a galeria ou regerar os modelos, rode `python galeria/empacotar.py` na raiz do projeto. O empacotamento usa Node.js e npm para obter o esbuild na primeira execução.

## Reproduzir a geração via MCP

O servidor local `blender/servidor_mcp.py` usa Python e inicia o Blender em modo batch. A geração foi testada no Blender 5.3 com um cliente MCP stdio, incluindo a descoberta e as chamadas da ferramenta.

Para usar o servidor pelo Codex CLI, rode na raiz do repositório:

```powershell
$servidor = (Resolve-Path 'blender/servidor_mcp.py').Path
codex mcp add paradise-blender -- python "$servidor"
codex mcp list
```

Em uma nova sessão do Codex, peça para chamar `gerar_personagem` com `personagem` igual a `victor` ou `severino`. O servidor procura o Blender no PATH e na pasta padrão do Windows. Em outra instalação, forneça `PARADISE_BLENDER` com o caminho completo do executável ao configurar o servidor. [Documentação do Codex sobre MCP](https://developers.openai.com/codex/mcp)

O comando regenera o `.blend` editável, o `.glb` usado na galeria e o `.png` renderizado na pasta do personagem. Salve edições manuais com outro nome se quiser preservá-las ao regerar o protótipo. As fotos serviram como referência visual e ficam fora do repositório.

## Organização dos modelos

Cada item tem uma pasta própria dentro da categoria. Guarde os arquivos editáveis, exportações e prévias juntos.

| Categoria | Estrutura |
| --- | --- |
| Personagens | `galeria/modelos/personagens/severino/` e `galeria/modelos/personagens/victor/` |
| Cenários | `galeria/modelos/cenarios/<nome-do-cenario>/` |
| Efeitos | `galeria/modelos/efeitos/<nome-do-efeito>/` |
