import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const pdfLibRoot = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1214-713-0_26.1214.713.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/pdf-lib';
const { PDFDocument, StandardFonts, rgb } = require(pdfLibRoot);

const repo = 'C:/www/Schlenker';
const sourceAl100 = path.join(repo, 'update mapping', 'SCHLENKER_V0011_AL100_IFM_AL1403_GRAPHICAL_REV01_2026-12-07.pdf');
const sourceLocalIo = path.join(repo, 'update mapping', 'SCHLENKER_V0012_PLC_LOCAL_IO_GRAPHICAL_REV10_2026-12-07.pdf');
const outputAl100 = path.join(repo, 'update mapping', 'SCHLENKER_REV13_4_AL100_IFM_AL1403_GRAPHICAL_REV02_2026-12-15.pdf');
const outputLocalIo = path.join(repo, 'update mapping', 'SCHLENKER_PLC_LOCAL_IO_GRAPHICAL_REV11_2026-12-15.pdf');
const outputAudit = path.join(repo, 'update mapping', 'SCHLENKER_REV13_4_IO_LINK_AL100_AL104_MAPPING_AUDIT_2026-12-15.pdf');

const C = {
  white: rgb(1, 1, 1),
  navy: rgb(0.075, 0.18, 0.33),
  blue: rgb(0.05, 0.39, 0.69),
  slate: rgb(0.23, 0.34, 0.47),
  green: rgb(0.05, 0.49, 0.32),
  paleBlue: rgb(0.91, 0.95, 0.98),
  paleGreen: rgb(0.83, 0.93, 0.87),
  stripe: rgb(0.91, 0.94, 0.97),
};

function cover(page, x, y, width, height) {
  page.drawRectangle({ x, y, width, height, color: C.white });
}

function drawText(page, text, x, y, font, size, color = C.navy) {
  page.drawText(text, { x, y, font, size, color });
}

async function buildAl100() {
  const doc = await PDFDocument.load(fs.readFileSync(sourceAl100));
  const page = doc.getPage(0);
  const regular = await doc.embedFont(StandardFonts.Helvetica);
  const bold = await doc.embedFont(StandardFonts.HelveticaBold);

  cover(page, 36, 728, 300, 30);
  drawText(page, 'TIA Portal rev13.4 offline hardware verification', 40, 739, regular, 13, C.slate);

  cover(page, 900, 785, 260, 28);
  drawText(page, 'REV13.4 / DOC REV 02 / 15 DEC 2026', 917, 798, bold, 11, C.slate);

  cover(page, 500, 584, 190, 24);
  drawText(page, '7 configured ports; X6 spare', 527, 596, regular, 9, C.slate);

  // Replace the complete X6 branch so no trace of the obsolete AL2330 assignment remains visible.
  cover(page, 635, 343, 520, 92);
  page.drawLine({ start: { x: 650, y: 343 }, end: { x: 650, y: 435 }, thickness: 1.1, color: C.navy });
  page.drawCircle({ x: 650, y: 389, size: 11, color: C.white, borderColor: C.slate, borderWidth: 1.5 });
  drawText(page, '6', 647.5, 386, bold, 9, C.slate);
  page.drawLine({ start: { x: 661, y: 389 }, end: { x: 790, y: 389 }, thickness: 1.2, color: C.slate });
  page.drawRectangle({ x: 728, y: 374, width: 34, height: 30, color: C.white, borderColor: C.slate, borderWidth: 1 });
  drawText(page, 'M12', 737, 386, bold, 8, C.slate);
  page.drawRectangle({ x: 790, y: 344, width: 360, height: 86, color: C.paleBlue, borderColor: C.blue, borderWidth: 1 });
  drawText(page, 'X6 / SPARE - not assigned', 803, 410, bold, 12, C.navy);
  drawText(page, 'No IO-Link device configured in rev13.4', 803, 392, regular, 10, C.slate);
  drawText(page, 'SPARE  |  no process address', 803, 374, bold, 9.5, C.blue);
  drawText(page, 'TL100 moved to direct PLC outputs DQ31-DQ34.', 803, 357, regular, 8.5, C.slate);

  cover(page, 34, 43, 1120, 52);
  drawText(page, 'X6 is spare. TL100 uses direct PLC outputs: DQ31 red, DQ32 amber, DQ33 green, DQ34 buzzer.', 39, 75, regular, 10, C.slate);
  drawText(page, 'Addresses: %Q7.3, %Q7.4, %Q7.5, %Q7.6. Software verified offline in rev13.4; field wiring/test remains pending.', 39, 57, regular, 9, C.slate);

  doc.setTitle('Schlenker rev13.4 | AL100 - IFM AL1403 graphical port map REV02');
  doc.setSubject('Corrected AL100 map: X6 spare; TL100 moved to direct PLC outputs');
  doc.setAuthor('Schlenker engineering');
  doc.setCreator('Codex / pdf-lib');
  doc.setProducer('pdf-lib');
  doc.setCreationDate(new Date('2026-12-15T20:30:00+11:00'));
  fs.writeFileSync(outputAl100, await doc.save());
}

async function buildLocalIo() {
  const doc = await PDFDocument.load(fs.readFileSync(sourceLocalIo));
  const regular = await doc.embedFont(StandardFonts.Helvetica);
  const bold = await doc.embedFont(StandardFonts.HelveticaBold);
  const titles = ['Ingressi digitali', 'Uscite digitali', 'Canali analogici'];

  for (let i = 0; i < 2; i += 1) {
    const page = doc.getPage(i);
    cover(page, 30, 758, 610, 58);
    drawText(page, `Schlenker | ${titles[i]}`, 34, 786, bold, 22, C.navy);
    drawText(page, 'Mappa PLC locale - REV11 - 15 dicembre 2026 - aggiornamento semaforo da rev13.4', 34, 770, regular, 11, C.slate);
  }

  // The analogue page is unchanged from REV10; retain its original title and mark that fact explicitly.
  const analoguePage = doc.getPage(2);
  drawText(analoguePage, 'Unchanged from REV10; REV11 change affects digital outputs DQ31-DQ34 only.', 35, 53, regular, 9, C.slate);

  const page = doc.getPage(1);
  const rows = [
    { y: 248, channel: 'DQ31', address: '%Q7.3', fn: 'TL100Red - luce rossa torretta macchina', ev: 'Software rev13.4 verificato; cablaggio diretto dichiarato, prova fisica pendente.' },
    { y: 232, channel: 'DQ32', address: '%Q7.4', fn: 'TL100Amber - luce arancione torretta macchina', ev: 'Software rev13.4 verificato; cablaggio diretto dichiarato, prova fisica pendente.' },
    { y: 216, channel: 'DQ33', address: '%Q7.5', fn: 'TL100Green - luce verde torretta macchina', ev: 'Software rev13.4 verificato; cablaggio diretto dichiarato, prova fisica pendente.' },
    { y: 200, channel: 'DQ34', address: '%Q7.6', fn: 'TL100Buzzer - buzzer solo per allarme critico', ev: 'Software rev13.4: AlarmCritical; cablaggio diretto dichiarato, prova fisica pendente.' },
  ];

  cover(page, 34, 198, 1122, 66);
  for (let i = 0; i < rows.length; i += 1) {
    const row = rows[i];
    page.drawRectangle({ x: 35, y: row.y, width: 1120, height: 16, color: i % 2 === 0 ? C.white : C.stripe });
    page.drawRectangle({ x: 176, y: row.y, width: 105, height: 16, color: C.paleGreen });
    const baseline = row.y + 5.8;
    drawText(page, row.channel, 42.8, baseline, regular, 9, rgb(0, 0, 0));
    drawText(page, row.address, 109.8, baseline, regular, 9, rgb(0, 0, 0));
    drawText(page, 'USED', 183.8, baseline, regular, 9, rgb(0, 0, 0));
    drawText(page, row.fn, 288.8, baseline, regular, 8.4, rgb(0, 0, 0));
    drawText(page, row.ev, 701.8, baseline, regular, 7.7, rgb(0, 0, 0));
  }

  cover(page, 34, 40, 1120, 30);
  drawText(page, 'REV11 change: DQ31-DQ34 reassigned to TL100 direct outputs. Offline software evidence only; field test is pending.', 35, 53, regular, 9, C.slate);

  doc.setTitle('Schlenker | Mappa PLC locale REV11');
  doc.setSubject('PLC local I/O update: TL100 on DQ31-DQ34');
  doc.setAuthor('Schlenker engineering');
  doc.setCreator('Codex / pdf-lib');
  doc.setProducer('pdf-lib');
  doc.setCreationDate(new Date('2026-12-15T20:30:00+11:00'));
  fs.writeFileSync(outputLocalIo, await doc.save());
}

function wrapText(text, font, size, maxWidth) {
  const words = String(text).split(/\s+/);
  const lines = [];
  let line = '';
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (font.widthOfTextAtSize(candidate, size) <= maxWidth || !line) {
      line = candidate;
    } else {
      lines.push(line);
      line = word;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function drawWrapped(page, text, x, top, width, font, size, color, lineHeight = size + 2, maxLines = 3) {
  const lines = wrapText(text, font, size, width).slice(0, maxLines);
  lines.forEach((line, index) => drawText(page, line, x, top - size - index * lineHeight, font, size, color));
}

async function buildAudit() {
  const doc = await PDFDocument.create();
  const regular = await doc.embedFont(StandardFonts.Helvetica);
  const bold = await doc.embedFont(StandardFonts.HelveticaBold);
  const pageSize = [1190.551, 841.8898];
  const masters = [
    {
      name: 'AL100', proxy: '%IB234..269 / %QB135',
      rows: [
        ['X1', 'O6P301 / SIO DI', 'Bottle shortage 1', '%I306.0', 'Used in FB13 with source-quality diagnostics'],
        ['X2', 'O6P301 / SIO DI', 'Bottle shortage 2', '%I307.0', 'Used in FB13 with source-quality diagnostics'],
        ['X3', 'O6P301 / SIO DI', 'Outfeed accumulation 1', '%I327.0', 'Used in FB13 with source-quality diagnostics'],
        ['X4', 'O6P301 / SIO DI', 'Outfeed accumulation 2', '%I328.0', 'Used in FB13 with source-quality diagnostics'],
        ['X5', 'CapperCylinder_IM5135 item', 'Capper cylinder; physical identity to confirm', '%I329.0', 'Not observed in FB13 cross-reference'],
        ['X6', 'SPARE / no item', 'No process assignment', '-', 'No address in rev13.4; TL100 is not on IO-Link'],
        ['X7', 'IM5135 / SIO DI', 'Capper maximum height', '%I331.0', 'Used in FB13 with source-quality diagnostics'],
        ['X8', 'IM5135 / SIO DI', 'Capper minimum height', '%I332.0', 'Used in FB13 with source-quality diagnostics'],
      ],
    },
    {
      name: 'AL101', proxy: '%IB198..233 / %QB134',
      rows: [
        ['X1', 'O5D100 / IO-Link', 'Bottle infeed detection', '%IW348; PQI %IB350', 'Process data and PQI used in FB13'],
        ['X2', 'O6P301 / SIO DI', 'Cap hopper low', '%I334.0', 'Used in FB13'],
        ['X3', 'O6P301 / SIO DI', 'Cap channel request', '%I335.0', 'Used in FB13'],
        ['X4', 'O6P301 item / DI', 'Cap channel empty', '%I336.0', 'Used in FB13'],
        ['X5', 'PN7094 / IO-Link', 'Machine air pressure', '%IW337; PQI %IB339', 'FB13 uses OUT2 %I338.1; full raw/PQI use not observed'],
        ['X6', 'Discrete DI', 'Capper cylinder passage', '%I347.0', 'Not observed in FB13 cross-reference'],
        ['X7', 'IM5135 / SIO DI', 'Filler cylinder passage', '%I341.0', 'Not observed in FB13 cross-reference'],
        ['X8', 'IM5135 / SIO DI', 'Screw jam / fallen bottle', '%I367.0', 'Used in FB13'],
      ],
    },
    {
      name: 'AL102', proxy: '%IB162..197 / %QB133',
      rows: [
        ['X1', 'LMT100 / IO-Link', 'CIP return product presence', '%IW344; PQI %IB346', 'Process data used; PQI use not observed in FB13'],
        ['X2', 'TA2405 / IO-Link', 'Product temperature', '%IW370; PQI %IB372', 'Not observed in FB13 cross-reference'],
        ['X3', 'PN7094 / IO-Link', 'Vacuum pressure', '%IW355; PQI %IB357', 'Process data used; PQI use not observed in FB13'],
        ['X4', 'Discrete DI', 'Distributor anti-rotation', '%I342.0', 'Not observed in FB13 cross-reference'],
        ['X5', 'LR2050 / IO-Link', 'Product tank level', '%IW364; PQI %IB366', 'Process data and PQI used in FB13'],
        ['X6', 'Discrete DI', 'Machine zero / valve 1', '%I340.0', 'Used in FB13'],
        ['X7', 'Discrete DI', 'CIP presence', '%I358.0', 'Used in FB13'],
        ['X8', 'Discrete DI', 'Customer product/pump presence', '%I343.0', 'Used in FB13; not the stack light'],
      ],
    },
    {
      name: 'AL103', proxy: '%IB270..305 / %QB136',
      rows: [
        ['X1', 'Disabled', 'No process assignment', '-', 'No address'],
        ['X2', 'IM5135 / SIO DI', 'Filler maximum height', '%I352.0', 'Used in FB13 with source-quality diagnostics'],
        ['X3', 'IM5135 / SIO DI', 'Filler minimum height', '%I353.0', 'Used in FB13 with source-quality diagnostics'],
        ['X4', 'Disabled', 'No process assignment', '-', 'No address'],
        ['X5', 'Spare SIO DI', 'Spare', '%I361.0', 'Not observed in FB13 cross-reference'],
        ['X6', 'Spare SIO DI', 'Spare', '%I362.0', 'Not observed in FB13 cross-reference'],
        ['X7', 'Spare SIO DI', 'Spare', '%I363.0', 'Not observed in FB13 cross-reference'],
        ['X8', 'Spare SIO DI', 'Spare', '%I373.0', 'Not observed in FB13 cross-reference'],
      ],
    },
    {
      name: 'AL104', proxy: '%IB126..161 / %QB132',
      rows: [
        ['X1', 'SIO DO', 'Cold water request', '%Q137.0', 'Written in FB13'],
        ['X2', 'SIO DO', 'Hot water request', '%Q138.0', 'Written in FB13'],
        ['X3', 'SIO DO', 'Acid request', '%Q139.0', 'Written in FB13'],
        ['X4', 'SIO DO', 'Citra / neutralizer request', '%Q160.0', 'Written in FB13'],
        ['X5', 'SIO DO', 'Discharge request', '%Q161.0', 'Written in FB13'],
        ['X6', 'SIO DO', 'Customer product request', '%Q162.0', 'Written in FB13'],
        ['X7', 'SIO DI', 'Customer Ready', '%I333.0', 'Read in FB13'],
        ['X8', 'SIO DI', 'Customer Stop / Fault', '%I351.0', 'Read in FB13'],
      ],
    },
  ];

  const coverPage = doc.addPage(pageSize);
  drawText(coverPage, 'SCHLENKER 36/10', 55, 770, bold, 13, C.slate);
  drawText(coverPage, 'IO-Link mapping audit - rev13.4', 55, 700, bold, 34, C.navy);
  drawText(coverPage, 'AL100 to AL104 / 40 ports / offline documentary verification', 55, 655, regular, 18, C.slate);
  coverPage.drawRectangle({ x: 55, y: 470, width: 1080, height: 130, color: C.paleBlue, borderColor: C.blue, borderWidth: 1 });
  drawText(coverPage, 'Verified', 75, 570, bold, 16, C.navy);
  drawWrapped(coverPage, 'Current TIA Portal V19 project Schlenker_rev13.4: device-item names and I/O addresses for all five masters. FB_Application cross-reference used to identify observed reads and writes.', 75, 548, 1000, regular, 13, C.slate, 18, 4);
  drawText(coverPage, 'Important limitation', 75, 480, bold, 14, C.navy);
  drawWrapped(coverPage, 'Offline evidence does not prove physical wiring, sensor identity, polarity, IODD/scaling, installed PLC contents or field behaviour. Items marked not observed in FB13 may be consumed elsewhere.', 75, 460, 1000, regular, 12, C.slate, 17, 4);
  drawText(coverPage, 'TL100 correction', 55, 380, bold, 16, C.navy);
  drawWrapped(coverPage, 'AL100/X6 is spare in rev13.4. The machine stack light is on direct PLC outputs DQ31-DQ34: red %Q7.3, amber %Q7.4, green %Q7.5, buzzer %Q7.6. Buzzer software command is AlarmCritical only.', 55, 360, 1080, regular, 13, C.slate, 18, 5);
  drawText(coverPage, 'Document date: 15 December 2026 (Australia/Sydney)', 55, 90, regular, 10, C.slate);

  const columns = [
    { title: 'Port', x: 55, width: 65 },
    { title: 'Configured item / mode', x: 120, width: 250 },
    { title: 'Function', x: 370, width: 300 },
    { title: 'Address', x: 670, width: 185 },
    { title: 'FB_Application evidence', x: 855, width: 280 },
  ];
  for (const master of masters) {
    const page = doc.addPage(pageSize);
    drawText(page, `${master.name} - IFM AL1403`, 55, 770, bold, 26, C.navy);
    drawText(page, `Master proxy ${master.proxy}`, 55, 742, regular, 12, C.slate);
    const headerY = 690;
    page.drawRectangle({ x: 55, y: headerY, width: 1080, height: 34, color: C.navy });
    for (const col of columns) drawText(page, col.title, col.x + 7, headerY + 11, bold, 10, C.white);
    const rowHeight = 64;
    for (let i = 0; i < master.rows.length; i += 1) {
      const row = master.rows[i];
      const y = headerY - (i + 1) * rowHeight;
      page.drawRectangle({ x: 55, y, width: 1080, height: rowHeight, color: i % 2 ? C.white : C.stripe });
      if (row[1].startsWith('Disabled') || row[1].startsWith('Spare') || row[1].startsWith('SPARE')) {
        page.drawRectangle({ x: 55, y, width: 65, height: rowHeight, color: C.paleBlue });
      }
      for (let c = 0; c < row.length; c += 1) {
        drawWrapped(page, row[c], columns[c].x + 7, y + rowHeight - 7, columns[c].width - 14, c === 0 ? bold : regular, c === 0 ? 11 : 9.2, c === 0 ? C.navy : rgb(0, 0, 0), 12, 4);
      }
    }
    drawText(page, 'Source: rev13.4 TIA offline readback and FB_Application cross-reference. Physical field verification pending.', 55, 75, regular, 9.5, C.slate);
  }

  const findings = doc.addPage(pageSize);
  drawText(findings, 'Open items and conflicts', 55, 770, bold, 28, C.navy);
  const bullets = [
    'AL100/X5 and AL101/X6 both carry capper-cylinder labels; their distinct physical roles must be confirmed.',
    'AL101/X5: FB13 currently uses OUT2 %I338.1; the complete raw process word and PQI use were not observed.',
    'AL102/X1 and X3: process words are used, but their PQI bytes were not observed in FB13.',
    'AL102/X2 temperature and X4 anti-rotation were not observed in the FB13 cross-reference.',
    'AL103/X5-X8 are configured spare inputs; configured spare does not prove physically free terminals.',
    'AL104 remains the legacy CIP/customer relay interface; avoid concurrent writers during the Anybus AMC migration.',
    'No online connection, PLC read, download, transfer, force, remote operation or device-memory change was performed.',
  ];
  let y = 700;
  for (const bullet of bullets) {
    findings.drawCircle({ x: 72, y: y - 6, size: 3.5, color: C.blue });
    drawWrapped(findings, bullet, 88, y + 4, 1015, regular, 13, C.slate, 18, 3);
    y -= 75;
  }
  drawText(findings, 'Disposition', 55, 135, bold, 15, C.navy);
  drawWrapped(findings, 'This document supersedes the historical AL100/X6 stack-light assignment for engineering use, while preserving every original source PDF unchanged.', 55, 118, 1080, regular, 12, C.slate, 17, 3);

  doc.setTitle('Schlenker rev13.4 | IO-Link AL100-AL104 mapping audit');
  doc.setSubject('Offline mapping audit for all five IFM AL1403 masters');
  doc.setAuthor('Schlenker engineering');
  doc.setCreator('Codex / pdf-lib');
  doc.setProducer('pdf-lib');
  doc.setCreationDate(new Date('2026-12-15T20:30:00+11:00'));
  fs.writeFileSync(outputAudit, await doc.save());
}

await buildAl100();
await buildLocalIo();
await buildAudit();
console.log(JSON.stringify({ outputAl100, outputLocalIo, outputAudit }, null, 2));
