'use strict';
document.querySelectorAll('.theme-toggle').forEach(button=>{
 const setIcon=()=>{button.textContent=document.documentElement.dataset.bsTheme==='dark'?'☀':'☾';};
 setIcon();button.addEventListener('click',()=>{const theme=document.documentElement.dataset.bsTheme==='dark'?'light':'dark';document.documentElement.dataset.bsTheme=theme;try{localStorage.setItem('placement-theme',theme)}catch(e){}setIcon(); if(window.Chart){Chart.defaults.color=theme==='dark'?'#c4c8e0':'#64748b';Object.values(Chart.instances).forEach(c=>{c.options.color=Chart.defaults.color;c.update();});}});
});
const sidebar=document.getElementById('sidebar'),menu=document.getElementById('menuToggle');
menu?.addEventListener('click',()=>{const open=sidebar.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));});
document.addEventListener('click',e=>{if(sidebar?.classList.contains('open')&&!sidebar.contains(e.target)&&!menu.contains(e.target)){sidebar.classList.remove('open');menu.setAttribute('aria-expanded','false');}});
document.querySelectorAll('.dismiss').forEach(b=>b.addEventListener('click',()=>b.closest('.notice').remove()));
document.querySelectorAll('.show-password').forEach(b=>b.addEventListener('click',()=>{const input=b.previousElementSibling;input.type=input.type==='password'?'text':'password';b.textContent=input.type==='password'?'Show':'Hide';}));
document.querySelectorAll('form[data-confirm]').forEach(f=>f.addEventListener('submit',e=>{if(!confirm(f.dataset.confirm))e.preventDefault();}));
const jobSearch=document.getElementById('jobSearch'),eligibleOnly=document.getElementById('eligibleOnly');
function filterJobs(){let count=0;document.querySelectorAll('#jobGrid .job-card').forEach(card=>{const visible=card.dataset.search.includes(jobSearch.value.toLowerCase().trim())&&(!eligibleOnly.checked||card.dataset.eligible==='yes');card.hidden=!visible;if(visible)count++;});document.getElementById('resultCount').textContent=count+' opportunities';document.getElementById('noMatches').hidden=count>0||!document.querySelector('#jobGrid .job-card');}
jobSearch?.addEventListener('input',filterJobs);eligibleOnly?.addEventListener('change',filterJobs);
const tableSearch=document.getElementById('tableSearch'),statusFilter=document.getElementById('statusFilter');
function filterRows(){const q=tableSearch?.value.toLowerCase().trim()||'';document.querySelectorAll('.filterable tbody tr').forEach(r=>{r.hidden=!r.textContent.toLowerCase().includes(q)||!!(statusFilter?.value&&r.dataset.status!==statusFilter.value);});}
tableSearch?.addEventListener('input',filterRows);statusFilter?.addEventListener('change',filterRows);
document.getElementById('exportCsv')?.addEventListener('click',()=>{const table=document.getElementById('exportTable');if(!table){alert('No placement records to export.');return;}const csv=Array.from(table.rows).filter(r=>!r.hidden).map(r=>Array.from(r.cells).map(c=>{let value=c.textContent.trim();if(/^[=+@\-\t\r]/.test(value))value="'"+value;return '"'+value.replaceAll('"','""')+'"';}).join(',')).join('\r\n');const url=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='placement-records.csv';a.click();URL.revokeObjectURL(url);});
