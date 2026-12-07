// Independent formula-engine check. Input contains only new final formulas and
// their fixed source cells; never pass a workbook containing study metrics.
import fs from 'node:fs/promises';
const {Workbook}=await import(process.env.ARTIFACT_TOOL_ENTRY || '@oai/artifact-tool');
const [input,output]=process.argv.slice(2);
if(!input || !output)throw new Error('Usage: node check_adjudication_excel.mjs projection.json fresh_report.json');
const groups=JSON.parse(await fs.readFile(input,'utf8'));let checked=0;const failures=[];
const col=s=>[...s].reduce((n,c)=>n*26+c.charCodeAt(0)-64,0);
for(const group of groups){
  const book=Workbook.create();const sheets={};
  for(const name of Object.keys(group.source_cells))sheets[name]=book.worksheets.add(name);
  for(const [name,cells] of Object.entries(group.source_cells)){
    let height=1,width=1;
    for(const address of Object.keys(cells)){const m=address.match(/^([A-Z]+)(\d+)$/);height=Math.max(height,Number(m[2]));width=Math.max(width,col(m[1]));}
    const matrix=Array.from({length:height},()=>Array(width).fill(null));
    for(const [address,value] of Object.entries(cells)){const m=address.match(/^([A-Z]+)(\d+)$/);matrix[Number(m[2])-1][col(m[1])-1]=value;}
    sheets[name].getRangeByIndexes(0,0,height,width).values=matrix;
  }
  const main=sheets['Aufgaben & Antworten'];
  for(const test of group.final_formulas)main.getRange(test.cell).formulas=[['='+test.formula]];
  await book.recalculate();
  for(const test of group.final_formulas){
    const actual=main.getRange(test.cell).values[0][0];checked++;
    if((actual??'')!==test.expected)failures.push({group:group.candidate_alias,cell:test.cell,engine_error:typeof actual==='string' && actual.startsWith('#')?actual:null});
  }
}
await fs.writeFile(output,JSON.stringify({checked,failures,success:failures.length===0,metric_formulas_present:false,native_excel_acceptance_implied:false},null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({formula_cells_checked:checked,mismatches:failures.length}));
if(failures.length)process.exitCode=1;
