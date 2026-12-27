# RAG e busca em documentos

RAG significa geração aumentada por recuperação: antes de responder, o
sistema busca trechos relevantes numa base de documentos e usa só esses
trechos como evidência. Assim a resposta fica presa ao que a base diz.

TF-IDF é uma técnica de busca lexical que pesa cada palavra pela
frequência no documento e pela raridade na coleção. Palavras raras e
específicas pesam mais, então a busca encontra os trechos mais parecidos
com a pergunta.

Citar a fonte de cada frase permite conferir a resposta no documento
original. Quando nenhum trecho tem evidência suficiente, o sistema deve
recusar a pergunta em vez de inventar uma resposta.
