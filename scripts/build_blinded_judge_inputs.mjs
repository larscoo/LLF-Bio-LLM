// Values-only authoring with the bundled artifact runtime. No master XLSM input.
import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const jobs = JSON.parse(await fs.readFile(process.argv[2], 'utf8'));
for (const job of jobs) {
  const rows = (await fs.readFile(job.input, 'utf8')).split('\n').filter(line => line.trim()).map(JSON.parse);
  const wb = Workbook.create();
  const sheet = wb.worksheets.add('Review inputs');
  const values = [['Task ID', 'Task category', 'Original question', 'Complete input (JSON)', 'Original public explanation'],
    ...rows.map(r => [r.task_id, r.task_type, r.question, JSON.stringify(r.input), r.explanation])];
  // Values-only source, no source workbook, comments, macros, names or formula caches.
  for (const row of values) {
    for (const v of row) if (typeof v === 'string' && v.length > 32767) throw new Error('Excel text limit; refuse truncation');
  }
  sheet.getRange(`A1:E${values.length}`).setNumberFormat('@');
  sheet.getRange(`A1:E${values.length}`).values = values.map(row => row.map(v => typeof v === 'string' && v.startsWith('=') ? "'" + v : v));
  const used = sheet.getRange(`A1:E${values.length}`);
  used.format.font = {name: 'Arial', size: 10};
  used.format.verticalAlignment = 'top';
  used.format.wrapText = true;
  sheet.getRange('A1:E1').format.fill = '#26374A';
  sheet.getRange('A1:E1').format.font = {name: 'Arial', size: 10, bold: true, color: '#FFFFFF'};
  sheet.getRange('A1:E1').format.rowHeight = 30;
  for (const [col, width] of [['A',38], ['B',25], ['C',78], ['D',70], ['E',100]]) sheet.getRange(`${col}:${col}`).format.columnWidth = width;
  used.format.autofitRows();
  sheet.freezePanes.freezeRows(1);
  sheet.showGridLines = false;
  wb.recalculate();
  const scan = await wb.inspect({kind:'match', searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!', options:{useRegex:true,maxResults:5},maxChars:1000});
  console.log(JSON.stringify({output:path.basename(job.output), inspection:scan.ndjson}));
  if (job.preview) {
    const preview = await wb.render({sheetName:sheet.name,range:'A1:E3',scale:1,format:'png'});
    await fs.writeFile(job.preview,new Uint8Array(await preview.arrayBuffer()));
  }
  const output = await SpreadsheetFile.exportXlsx(wb);
  await output.save(job.output);
}
