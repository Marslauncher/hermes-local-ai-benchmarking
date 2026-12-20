"use strict";

(() => {
  let indexPromise, dialog, body, title, currentPath, returnFocus;
  const history = [];
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  function receiptPath(href) {
    try {
      const url = new URL(href, document.baseURI);
      if (url.hostname !== "github.com") return null;
      const match=url.pathname.match(/^\/Marslauncher\/hermes-local-ai-benchmarking\/blob\/main\/(results\/(?:intelligence\/[^/]+\.json|capability-showdown\/[^/]+\/[^/]+\/receipt\.json))$/i);
      return match ? decodeURIComponent(match[1]) : null;
    } catch { return null; }
  }
  function safeLink(label, url) {
    try {
      const parsed=new URL(url,document.baseURI);
      if (!["https:","http:"].includes(parsed.protocol)) return null;
      const a=make("a","",label);a.href=parsed.href;return a;
    } catch {return null;}
  }
  function ensureDialog() {
    if (dialog) return;
    dialog=make("dialog","benchmark-response-modal");
    dialog.setAttribute("aria-labelledby","response-modal-title");
    const header=make("div","response-modal-header");
    title=make("h2","","Recorded benchmark response");title.id="response-modal-title";
    const close=make("button","response-close","Close");
    close.type="button";close.addEventListener("click",()=>dialog.close());
    header.append(title,close);
    body=make("div","response-modal-content");
    dialog.append(header,body);
    dialog.addEventListener("close",()=>{history.length=0;returnFocus?.focus();});
    document.body.append(dialog);
  }
  async function readIndex() {
    if (!indexPromise) indexPromise=fetch("assets/responses/index.json",{cache:"no-cache"})
      .then(response=>response.ok?response.json():{entries:{}})
      .then(data=>data.entries??{}).catch(()=>({}));
    return indexPromise;
  }
  function outputBlock(parent,label,text,fallback) {
    parent.append(make("h3","",label));
    if (typeof text==="string"&&text.trim()) parent.append(make("pre","response-text",text));
    else parent.append(make("p","response-unavailable",fallback));
  }
  function facts(parent,entries) {
    const facts=make("dl","response-facts");
    for (const [label,value] of entries) {
      if (value===undefined||value===null||value==="") continue;
      facts.append(make("dt","",label),make("dd","",String(value)));
    }
    if(facts.childNodes.length)parent.append(facts);
  }
  function gradeDetails(parent,grade={}) {
    parent.append(make("h3","","Why this score"));
    facts(parent,[
      ["Status",grade.status],["Normalized answer",typeof grade.normalized_passed==="boolean"?(grade.normalized_passed?"Pass":"Fail"):undefined],
      ["Strict format",typeof grade.strict_passed==="boolean"?(grade.strict_passed?"Pass":"Fail"):undefined],
      ["Code grade",grade.code_grade_reason],["Score",grade.score!==undefined&&grade.score!==null?`${grade.score}/${grade.max_score??100}`:undefined]
    ]);
    if(grade.explanation||grade.reason) parent.append(make("p","",grade.explanation??grade.reason));
    if(Array.isArray(grade.criteria)&&grade.criteria.length) {
      const viewport=make("div","response-criteria-overflow");
      const table=make("table","response-criteria");
      const head=table.createTHead().insertRow();
      for(const label of ["Criterion","Points","Verified"]) {const th=make("th","",label);th.scope="col";head.append(th);}
      const rows=table.createTBody();
      for(const criterion of grade.criteria) {
        const row=rows.insertRow();
        const name=make("th","",criterion.name??"Criterion");name.scope="row";
        row.append(name,make("td","",`${criterion.points??"—"}/${criterion.max_points??"—"}`),make("td","",criterion.verified===true?"Yes":criterion.verified===false?"No":"—"));
      }
      viewport.append(table);parent.append(viewport);
    }
  }
  function artifactLinks(parent, items) {
    if(!Array.isArray(items)||!items.length)return;
    const list=make("ul","response-artifacts");
    for(const item of items) {
      const url=typeof item==="string"?item:item.url;
      const label=typeof item==="string"?"Artifact":item.label??item.file??"Artifact";
      const a=safeLink(label,url);
      if(a){const li=make("li");li.append(a);list.append(li);}
    }
    if(list.childNodes.length)parent.append(make("h3","","Output artifacts"),list);
  }
  function renderAsset(asset,path) {
    title.textContent=asset.title??"Recorded benchmark response";
    const intro=make("p","response-meta", [asset.model,asset.host,asset.runtime,asset.reasoning].filter(Boolean).join(" · "));
    body.replaceChildren(intro);
    if(asset.response_scope)body.append(make("p","chart-muted",asset.response_scope));
    if(history.length) {
      const back=make("button","response-back","Back to previous response");back.type="button";
      back.addEventListener("click",()=>openPath(history.pop(),false));body.append(back);
    }
    facts(body,[["Cohort",asset.cohort],["Score",asset.score],["Coverage / rubric",asset.score_detail]]);
    const source=safeLink("Measurement receipt",`https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/${path}`);
    const method=asset.methodology_url?safeLink("Scoring methodology",asset.methodology_url):null;
    const links=make("nav","response-source-links");if(source)links.append(source);if(method)links.append(method);body.append(links);
    const cases=Array.isArray(asset.cases)?asset.cases:[];
    if(!cases.length){body.append(make("p","response-unavailable","No public response cases are available for this recorded attempt."));return;}
    const selector=make("label","response-case-picker","Inspect a test case");
    const select=make("select");
    cases.forEach((entry,i)=>select.append(new Option(`${entry.test_id||entry.category||"Task"} · ${entry.case_id??i+1}`,String(i))));
    selector.append(select);
    if(cases.length>1)body.append(selector);
    const panel=make("section","response-case");
    panel.setAttribute("aria-label","Recorded case");
    body.append(panel);
    function displayCase() {
      const entry=cases[Number(select.value)||0];
      panel.replaceChildren();
      facts(panel,[["Case",entry.case_id],["Benchmark",entry.test_id??entry.category]]);
      outputBlock(panel,"Prompt",entry.prompt,"The exact academic question is available through its pinned dataset source and case ID.");
      if(entry.prompt_source_url){const a=safeLink("Open prompt / dataset source",entry.prompt_source_url);if(a)panel.append(a);}
      outputBlock(panel,"Actual model response",entry.response,"No shareable visible response was recorded for this attempt.");
      const redactions=Array.isArray(entry.response_redactions)?entry.response_redactions.join(", "):entry.response_redactions;
      if(redactions)panel.append(make("p","chart-muted",`Public-safe redactions: ${redactions}.`));
      gradeDetails(panel,entry.grade);
      const m=entry.measurements??{};
      facts(panel,[["Generated decode (tok/s)",m.decode_tok_s],["First token (s)",m.first_token_s],["First visible answer (s)",m.first_visible_s],["Wall time (s)",m.wall_s],["Generated tokens",m.output_tokens],["Finish reason",m.finish_reason]]);
      artifactLinks(panel,entry.artifacts??asset.artifacts);
      if(Array.isArray(asset.references)&&asset.references.length){
        const refs=make("div","response-reference-links");
        for(const ref of asset.references){
          if(!ref.receipt_path||ref.receipt_path===path)continue;
          const button=make("button","response-reference",ref.label??"Recorded reference output");button.type="button";
          button.addEventListener("click",()=>openPath(ref.receipt_path,true));refs.append(button);
        }
        if(refs.childNodes.length)panel.append(make("h3","","Recorded matched reference outputs"),make("p","chart-muted","Reference runs use the same native task fixture and their recorded effort. No academic 54-case cloud baseline is inferred."),refs);
      }
    }
    select.addEventListener("change",displayCase);displayCase();
  }
  async function openPath(path,push) {
    ensureDialog();
    if(push&&currentPath)history.push(currentPath);
    if(!dialog.open){returnFocus=document.activeElement;dialog.showModal();}
    currentPath=path;title.textContent="Loading recorded response";
    body.setAttribute("aria-busy","true");body.replaceChildren(make("p","","Loading benchmark evidence…"));
    try{
      const index=await readIndex();
      const file=index[path];
      if(typeof file!=="string"||!/^assets\/responses\/[a-z0-9._-]+\.json$/i.test(file))throw new Error("No published response payload");
      const response=await fetch(file,{cache:"no-cache"});
      if(!response.ok)throw new Error("Response evidence could not be loaded");
      const asset=await response.json();
      if(path===currentPath&&dialog.open)renderAsset(asset,path);
    }catch{
      if(path===currentPath&&dialog.open){
        title.textContent="Response evidence";
        body.replaceChildren(make("p","response-unavailable","A public response payload is unavailable for this recorded attempt. The measurement and grading receipt remains available."));
        const a=safeLink("Open recorded receipt",`https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/${path}`);if(a)body.append(a);
        if(history.length){const back=make("button","response-back","Back");back.type="button";back.addEventListener("click",()=>openPath(history.pop(),false));body.append(back);}
      }
    }finally{body.removeAttribute("aria-busy");}
  }
  window.benchmarkResponseButton=function(href){
    const path=receiptPath(href);if(!path)return null;
    const button=make("button","response-drilldown-button","View response");button.type="button";
    button.title="Inspect the recorded prompt, actual response, grade and reference outputs";
    button.addEventListener("click",()=>openPath(path,false));
    return button;
  };
})();
