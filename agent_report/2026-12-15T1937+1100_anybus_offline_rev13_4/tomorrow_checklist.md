# Checklist di commissioning Anybus AMC

Questa checklist non costituisce autorizzazione a comunicare con il PLC o con il gateway.

1. Ottenere la conferma corrente che il PLC raggiungibile è il target di sviluppo/test e che non esiste percorso verso la produzione.
2. Verificare visivamente target e progetto: `Schlenker_rev13.4`, PLC di sviluppo `192.168.10.1`, Anybus MAC `00-30-11-96-FD-A5`.
3. Leggere senza scrivere il nome PROFINET attuale del dispositivo e confrontarlo con il nome atteso dal progetto. Non presumere che `anybus_amc` e `anybusxbamcc4bd` siano equivalenti.
4. Confermare sul gateway la relazione tra 16 byte line-to-filler e 20 byte filler-to-line, inclusi byte order e DINT order, con un test a pattern noto e clear-to-zero.
5. Confermare il mapping PLC: input byte 374..389 verso `LineRx[0..3]`; output byte 163..182 da `LineTx[0..4]`. Non attivare il binding prima del test di direzione e ordine.
6. Confermare ownership e permissivi di PU22, gestione perdita heartbeat, arresto/hold e riarmo deliberato.
7. Solo dopo queste conferme, integrare la chiamata di `FB_AMCInterfaceRev0013` nella catena ciclica, compilare nuovamente e salvare un nuovo candidato se necessario.
8. Prima del download, richiedere autorizzazione esplicita corrente per il target e per l'operazione esatta; eseguire il download PLC una sola volta e verificare diagnostica PROFINET e frame senza forzare uscite.
9. La HMI non è necessaria per il solo hardware Anybus; eventuali modifiche HMI richiedono verifica separata e download separato.
