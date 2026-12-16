# Schlenker rev13.4 — preparazione Anybus AMC offline

Data/ora di riferimento: 2026-12-15, Australia/Sydney (UTC+11).

## Esito

Il candidato nativo `C:\Tia Projects\Development\Schlenker_rev13.4\Schlenker_rev13.4.ap19` è stato verificato, compilato e salvato esclusivamente offline in TIA Portal V19. Non sono stati eseguiti accesso online, lettura dal PLC, download, transfer, modifica di memoria dispositivo, forzatura o operazione su apparecchiature.

La configurazione hardware offline dell'`anybus_amc` è coerente con i dati disponibili:

- GSD: `GSDML-V2.44-HMS-ANYBUS-COMMUNICATOR-20240226.XML`;
- IP PROFINET nel progetto: `192.168.10.3`;
- subnet: `255.255.255.0`, collegata a `PN/IE_1`;
- modulo `IN 0016`: 16 byte di input PLC, indirizzo iniziale byte 374;
- modulo `OUT 0020`: 20 byte di output PLC, indirizzo iniziale byte 163;
- il dispositivo distinto `anybus-smc` è rimasto separato e non è stato modificato.

La dimensione dei moduli corrisponde ai frame documentati: 4 DINT line-to-filler (16 byte) e 5 DINT filler-to-line (20 byte). La compilazione hardware e PLC è terminata con 0 errori e 0 warning; il progetto è stato salvato.

## Lacuna bloccante per l'attivazione logica

Il blocco `FB_AMCInterfaceRev0013` esiste ed è consistente, ma la sorgente TIA generata lo qualifica esplicitamente come `UNCALLED DRAFT`. Non contiene binding assoluti agli I/O e richiede una conversione byte-order verificata indipendentemente. La catena ciclica verificata è `Main -> FB_Application`; le cross-reference di `FB_Application` mostrano la chiamata a `FB_AMCProcessPreparation008`, ma non una chiamata a `FB_AMCInterfaceRev0013`.

Di conseguenza, il download del candidato così com'è caricherebbe la configurazione hardware Anybus, ma non prova né attiva l'interfaccia logica completa del frame AMC. Non è stato aggiunto un collegamento speculativo perché restano da confermare byte order, binding tra `%I/%Q` e array DWord, nome PROFINET effettivo atteso dal progetto e i permissivi/ownership di PU22.

## Evidenze

- `tia_anybus_device_view.png`: vista dispositivo TIA con `anybus_amc`, `IN 0016` e `OUT 0020`.
- Compilazione hardware: richiesta `c54be03891bb4536bd62e652ba8685f0`, stato `Success`, 0 errori, 0 warning.
- Compilazione PLC: richiesta `e036baf22eda4ec69c4794efbafd34a5`, stato `Success`, 0 errori, 0 warning.
- Salvataggio progetto: richiesta `776c5999f40a4ada9c8dbe21339a5acb`, eseguito con successo.
- Export AML Anybus: SHA-256 `C074BA7259D1C16F069F660AC66A3F571FA471A26E7319F9ECDD405F0E8A34BA`; export dispositivo eseguito con 0 errori e 0 warning.
- Cross-reference di `FB_Application`: SHA-256 `08b6b939ac5b6408524a8a1e8e010f5fcdeb9b7823505950be24109856918480`.
- Sorgente TIA di `FB_AMCInterfaceRev0013`: SHA-256 `0424f9380291cdf2ef21da03ec0f3172ab071aa21945ad6974843a73dc5c2aa0`.
- Fonte approvata `rev13.3` prima/dopo: SHA-256 `A568B4A6C2B10AFE757E06FF1F4A084342AB3C7C5848D59FDB6F421106080D31` (immutata).

Il file `.ap19` del candidato era bloccato da TIA durante il controllo finale, quindi il suo hash diretto non è stato acquisito. Il salvataggio è comprovato dal risultato nativo `SaveProject` sopra indicato.
