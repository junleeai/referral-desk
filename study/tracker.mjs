import { Workbook, SpreadsheetFile, FileBlob } from "@oai/artifact-tool";
import fs from "node:fs/promises";
import assert from "node:assert/strict";

const [dir, destination] = process.argv.slice(2);
const records = JSON.parse(await fs.readFile(dir+"/example.json","utf8"));
const wb = Workbook.create({defaultFont:"Helvetica Neue"});
const s = wb.worksheets.add("Tracker");
const range = a => s.getRange(a);
const end = 7 + records.length;
const day = d => d ? new Date(d+"T00:00:00Z") : null;
s.showGridLines=false;
range("A1").format.columnWidth=2;
range("B2").values=[["Synthetic referral tracker"]];
range("B2:O2").format.borders={bottom:{style:"thin",color:"#87B2C2"}};
range("B2").format.font={size:14,bold:true,color:"#173953"};
range("B3").values=[["Tracker"]];
range("B5:G5").values=[["Check date",day("2026-10-11"),"Default days",7,"Due",""]];
range("C5").setNumberFormat("yyyy-mm-dd");
range("C5").format.fill=range("E5").format.fill="#FFF0C3";
range("G5").formulas=[['=COUNTIF(M8:M'+end+',"Due")']];
range("H5").values=[["Filter Due or Review. Update the next contact date after each staff action."]];
range("A7").values=[["x"]];
range("A7").format.font.color="#C5D2DA";
range("B7:O7").values=[["Referral","Patient ID","Clinic","Specialty","Code","Created","Status","Docs complete","Source UTC","Next contact","Deadline","Follow-up","Missing info","Duplicate"]];
const prepared=records.map(([ref,p,c,specialty,k,d,status,docs,time,next])=>
    [ref,p,c,specialty,k,day(d),status,docs,new Date(time),day(next)]);
range("B8:K"+end).values=prepared;
range("L8:O8").formulas=[[
  '=IF(H8<>"Pending","",IF(K8<>"",K8,IF(OR(G8="",$E$5="",$E$5<0),"Check",G8+$E$5)))',
  '=IF(H8="","Check",IF(H8<>"Pending","",IF(OR(L8="Check",$C$5=""),"Check",IF(L8<=$C$5,"Due","Later"))))',
  '=IF(OR(C8="",F8="",I8<>"yes"),"Review","")',
  '=IF(C8="","",IF(COUNTIFS($C$8:$C$'+end+',C8,$D$8:$D$'+end+',D8,$E$8:$E$'+end+',E8,$G$8:$G$'+end+',G8)>1,"Review",""))'
]];
range("L8:O"+end).fillDown();
range("J8:J"+end).setNumberFormat("yyyy-mm-dd hh:mm");
const table=s.tables.add("B7:O"+end,true,"Referrals");
table.showFilterButton=true;
table.style="TableStyleLight1";
range("B7:O"+end).format.font.size=10;
range("B7:O"+end).format.rowHeight=19;
range("B7:O"+end).format.verticalAlignment="center";
range("B7:O7").format.fill="#D6EAF0";
range("B7:O7").format.font={bold:true,color:"#123B50",size:10};
range("B7:O7").format.horizontalAlignment="center";
[17,23,16,19,12,16,17,21,28,18,16,17,18,16].forEach((w,i)=>s.getCell(6,i+1).format.columnWidth=w);
for(const col of ["G","K","L"]) range(col+"8:"+col+end).setNumberFormat("yyyy-mm-dd");
for(const [col,values] of [["H",["Pending","Scheduled","Completed","Cancelled"]],["I",["yes","no"]],["D",["Clinic_A","Clinic_B","Clinic_C","Clinic_D"]]]){
    range(col+"8:"+col+end).dataValidation={rule:{type:"list",values}};
}
for(const col of ["M","N","O"]){
    const text=col==="M"?"Due":"Review";
    range(col+"8:"+col+end).conditionalFormats.addCustom('='+col+'8="'+text+'"',{fill:"#FFE7C4",font:{bold:true,color:"#803C0A"}});
}
s.freezePanes.freezeRows(7);
wb.recalculate();
console.log((await wb.inspect({kind:"region",sheetId:"Tracker",range:"L8:O9",maxChars:350})).ndjson);
await fs.writeFile(dir+"/preview.png",new Uint8Array(await (await wb.render({sheetName:"Tracker",range:"A1:O15",scale:1,format:"png"})).arrayBuffer()));
const file=await SpreadsheetFile.exportXlsx(wb);
await file.save(destination);
const reopened=await SpreadsheetFile.importXlsx(await FileBlob.load(destination));
const tab=reopened.worksheets.getItem("Tracker");
const vals=tab.getRange("M8:O"+end).values;
let dueCount=0;
records.forEach(([ref,p,c,spec,k,d,status,docs,time,next],i)=>{
    const due=next?day(next)<=day("2026-10-11"):day(d)<=day("2026-10-04");
    const dup=p && records.filter(r=>r[1]===p&&r[2]===c&&r[3]===spec&&r[5]===d).length>1;
    const expected=[status==="Pending"?(due?"Due":"Later"):"",(!p||!k||docs==="no")?"Review":"",dup?"Review":""];
    dueCount+=Number(expected[0]==="Due");
    assert.deepEqual(vals[i].map(x=>x??""),expected);
});
assert.equal(tab.getRange("G5").values[0][0],dueCount);
tab.getRange("H8").values=[["Pending"]];
tab.getRange("K8").values=[[day("2026-10-11")]];
reopened.recalculate();
assert.equal(tab.getRange("M8").values[0][0],"Due");
tab.getRange("H8").values=[["Completed"]];
reopened.recalculate();
assert.equal(tab.getRange("M8").values[0][0]??"","");
console.log("Tracker verified",records.length,dueCount);
