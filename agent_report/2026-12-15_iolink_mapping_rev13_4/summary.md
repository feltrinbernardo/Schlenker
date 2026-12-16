# Schlenker rev13.4 — verifica mappatura IO-Link e correzione semaforo

Data: 2026-12-15T20:37:17+11:00 (Australia/Sydney)

## Esito

La configurazione hardware offline del progetto `Schlenker_rev13.4` è stata verificata per tutte le 40 porte di AL100–AL104. La torretta TL100 non appartiene più ad AL100/X6: X6 risulta senza item e senza indirizzo di processo. Il semaforo è comandato direttamente dalle uscite PLC locali:

| Canale | Indirizzo | Funzione software |
|---|---|---|
| DQ31 | `%Q7.3` | `TL100Red` |
| DQ32 | `%Q7.4` | `TL100Amber` |
| DQ33 | `%Q7.5` | `TL100Green` |
| DQ34 | `%Q7.6` | `TL100Buzzer`, comandato solo da `AlarmCritical` |

## Nuovi documenti

- `update mapping/SCHLENKER_REV13_4_AL100_IFM_AL1403_GRAPHICAL_REV02_2026-12-15.pdf` — 1 pagina, AL100/X6 corretto come spare.
- `update mapping/SCHLENKER_PLC_LOCAL_IO_GRAPHICAL_REV11_2026-12-15.pdf` — 3 pagine, DQ31–DQ34 aggiornate.
- `update mapping/SCHLENKER_REV13_4_IO_LINK_AL100_AL104_MAPPING_AUDIT_2026-12-15.pdf` — 7 pagine, mappatura completa AL100–AL104 e lacune.

Gli originali non sono stati sovrascritti:

- `SCHLENKER_V0011_AL100_IFM_AL1403_GRAPHICAL_REV01_2026-12-07.pdf` — SHA-256 `D72FE54B697594F08AF54A0601F5DD85F49ED244668AB91F64E1093992FFDABD`.
- `SCHLENKER_V0012_PLC_LOCAL_IO_GRAPHICAL_REV10_2026-12-07.pdf` — SHA-256 `40616C9C4AAC8F18F8F8EA784A9EAE8C905759EEC01F0AD11D1BC9776EE54F09`.

Hash dei nuovi PDF:

- AL100 REV02: `5813A0CD828754DC88473917618C1C7A3F477D963A815E8C3C552BDCFDBE5A91`.
- PLC local I/O REV11: `2D3AAA41A4C4B6ACE9C47B35C3C8C6C37BB9965BC24B01EF269C4F6C9F69CABE`.
- Audit IO-Link rev13.4: `20E9550FC10D7C654CA6B9957CF147DAA735CEAE40E45EFEC60F89A25B728492`.

## Evidenza usata

- Progetto offline: `C:\Tia Projects\Development\Schlenker_rev13.4\Schlenker_rev13.4.ap19`.
- Readback TIA V19 dei nomi item e indirizzi di AL100, AL101, AL102, AL103 e AL104.
- Cross-reference completa di `FB_Application` e sorgente SCL esportata offline.
- PDF storici presenti in `C:\www\Schlenker\update mapping`.

## Lacune e punti aperti

- AL100/X5 e AL101/X6 hanno entrambi etichette collegate al cilindro tappatore; le funzioni fisiche distinte devono essere confermate.
- AL101/X5: `FB_Application` usa `OUT2` `%I338.1`; non è stato osservato l'uso completo di dato grezzo e PQI.
- AL102/X1 e X3: il dato di processo è usato, ma il PQI non è stato osservato in `FB_Application`.
- AL102/X2 temperatura e AL102/X4 anti-rotazione non sono stati osservati nella cross-reference di `FB_Application`.
- AL103/X5–X8 sono spare configurate; ciò non prova che i morsetti siano fisicamente liberi.
- Le diciture “non osservato in FB13” non escludono consumi in altri blocchi.

## Limiti della verifica

È una verifica offline. Non prova cablaggio fisico, identità dei sensori, polarità, scaling/IODD, contenuto installato nel PLC o comportamento in campo. Non sono stati eseguiti online, read/upload dal PLC, download, transfer, force, cambio stato controller o scrittura su dispositivi.

