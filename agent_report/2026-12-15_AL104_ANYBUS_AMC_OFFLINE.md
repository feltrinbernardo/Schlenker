# Fusione AL104 → Anybus AMC — checkpoint offline

Data: 2026-12-15 (Australia/Sydney)

## Esito

È stato preparato il candidato offline `Schlenker_rev13.5`, preservando
`Schlenker_rev13.4` come sorgente immutabile. La funzione CIP precedentemente
associata a IO-Link AL104 è stata tradotta nel contratto strutturato Anybus AMC
in due blocchi nuovi e volutamente non chiamati:

- `FB_AMCInterfaceRev0014 (FB52)`: frame, heartbeat, permissivi, Velcorin,
  PU22 e interlock informativi PU41;
- `FB_AMCCIPCoordinatorRev0014 (FB53)`: coordinamento della migrazione,
  disattivazione logica delle uscite legacy AL104 e uso dei segnali AMC.

Compilazione software TIA Portal V19: **0 errori, 1 warning**. Il warning è
relativo all'assenza di un livello di protezione configurato per `PLC_1`, non ai
nuovi blocchi. Il progetto è stato salvato dopo la compilazione.

## Fusione semantica

- AL104 X1–X4 (richieste separate acqua fredda, acqua calda, acido, citra):
  sostituite semanticamente dal numero fase CIP ricevuto via Anybus. La
  mappatura fase→valvole locali non è stata attivata senza conferma di processo.
- AL104 X5 (scarico): sostituito da `DrainRequest`, `DrainComplete` e
  `DrainFault`.
- AL104 X6 (richiesta prodotto): sostituito da richiesta/marcia PU22 e relativo
  setpoint nel quinto DINT, con feedback `ProductOK`, `PU22Running` e
  `PU22Fault`.
- AL104 X7/X8 (ready e stop/fault cliente): sostituiti dallo stato strutturato
  della comunicazione, heartbeat, CIP e interlock AMC.
- Le uscite legacy AL104 X1–X6 sono predisposte a false nel coordinatore; X7/X8
  non sono usati come permissivi. Il coordinatore non è ancora chiamato, quindi
  il comportamento installato non è stato alterato.

## Cosa non è stato fatto

- nessuna rimozione fisica o modifica cablaggio AL104;
- nessun collegamento runtime a `FB_Application`;
- nessun accesso online, lettura da PLC, download, transfer o modifica rete;
- nessuna prova sul dispositivo Anybus o sul PLC;
- nessun comando a PU41, PU22, 125Y3 o valvole.

## Decisioni operative ricevute

- le quattro fasi macchina ufficiali sono:
  1. `Production Off` — già collaudata;
  2. `Production` — prossima fase da implementare e collaudare;
  3. `Runout Production` — da affrontare dopo Production;
  4. `CIP Request` — da affrontare dopo Runout Production;
- i passi CIP 0..6 sono sottostati della fase macchina `CIP Request` e non
  ulteriori fasi macchina;
- “citra” **non** coincide con acid wash e deve restare una fase distinta;
- la fase CIP 6 hot water/sanitise è richiesta;
- la matrice fase CIP→valvole sarà confermata successivamente;
- lo scarico `125Y3` sarà una fase temporizzata, senza aggiungere un sensore
  dedicato; la durata non è ancora definita;
- gestione, rampe e feedback PU22 saranno ricavati dal PDF `Production Phase`;
- AL104 sarà eliminato dalla logica CIP soltanto dopo la validazione completa
  della comunicazione Anybus.

## Decisioni ancora necessarie prima dell'attivazione

1. acquisire e verificare il PDF `Production Phase` per completare la fase 2;
2. approvare la matrice fase CIP→valvole e gli eventuali impulsi seat-lift;
3. definire dove si colloca la fase citra distinta nel ciclo AMC;
4. definire durata dello scarico 125Y3 e comportamento al timeout;
5. confermare comportamento di restart e rollover heartbeat;
6. verificare sul campo byte order, clear-to-zero e assembly Anybus.

Questi punti bloccano l'attivazione runtime, non la preparazione offline già
compilata.
