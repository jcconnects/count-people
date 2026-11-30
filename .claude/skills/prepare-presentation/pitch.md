# Pitch de 1 minuto

Para quem passa pelo pôster: problema, ideia e resultado, em cerca de 140 palavras. Entre parênteses, o cartão do pôster para apontar. Os números são do teste, em `docs/experimentos.md`; se mudarem lá, mude aqui.

**(O problema)** O auditório já tem uma câmera PTZ, que filma os eventos. Queremos responder com ela, sem instalar nada: quantas pessoas há na sala agora? Nenhuma vista mostra a plateia inteira com resolução, então a câmera passa por 12 vistas fixas, que se sobrepõem. Quem aparece em duas seria contado duas vezes.

**(A ideia)** A câmera só gira e dá zoom em torno do próprio centro. Por isso uma homografia, uma matriz 3×3, leva um ponto de uma vista ao mesmo lugar da sala na outra, e cada pessoa é contada uma vez só.

**(Resultados no teste)** Em seis ciclos de teste, com até 125 pessoas, o YOLO erra em média 2,5 pessoas por ciclo; somando as vistas, o erro seria 29,5. E um modelo multimodal de 27 bilhões de parâmetros perde para ele, com 13,7. O erro que sobra é gente em pé.
