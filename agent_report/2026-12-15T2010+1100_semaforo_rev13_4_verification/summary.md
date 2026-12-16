# Verifica semaforo macchina — Schlenker rev13.4

Data: 2026-12-15, Australia/Sydney (UTC+11).

## Esito

La modifica software del semaforo TL100 è presente nel candidato offline `Schlenker_rev13.4`.

| Funzione richiesta | Tag PLC | Indirizzo nel progetto | Logica verificata |
|---|---|---:|---|
| Rosso, DQ31 | `TL100Red` | `%Q7.3` | stessa indicazione di arresto/standstill della lampada STOP pannello |
| Arancio, DQ32 | `TL100Amber` | `%Q7.4` | `DB_Global.AlarmWarning` |
| Verde, DQ33 | `TL100Green` | `%Q7.5` | consenso sicurezza e marcia, senza allarme critico o richiesta di arresto |
| Buzzer, DQ34 | `TL100Buzzer` | `%Q7.6` | `DB_Global.AlarmCritical` soltanto |

La sorgente corrente dichiara esplicitamente che TL100 usa le uscite PLC dirette. Le cross-reference mostrano una sola scrittura per ciascuno dei quattro tag da `FB_Application`; non è stato trovato un comando TL100 attraverso AL102/IO-Link.

## Evidenza

- Sorgente generata nativamente da TIA Portal V19 dal blocco corrente `FB_Application`.
- SHA-256 della sorgente di verifica: `f6a0dea73ebef8388b8838bacf17d4bcfe33e178ac689395cf1bb6173e448133`.
- Righe rilevanti: 2923–2934 della sorgente generata.
- Il candidato `rev13.4` era già stato compilato con 0 errori e 0 warning e salvato nella preparazione offline precedente.

## Limite della verifica

Questa è una verifica offline del programma. Non prova il cablaggio fisico, la corrispondenza reale dei morsetti DQ31–DQ34, l'accensione delle lampade o il buzzer. Questi quattro punti devono essere verificati in campo senza forzare uscite, usando una procedura di commissioning autorizzata.
