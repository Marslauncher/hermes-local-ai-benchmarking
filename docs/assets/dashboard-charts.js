"use strict";

// Small, dependency-free charts built directly from the published comparison cells.
(() => {
  const svgNS = "http://www.w3.org/2000/svg";
  const levels = ["Off", "Low", "Medium", "High"];
  const finite = value => typeof value === "number" && Number.isFinite(value);
  const fmt = value => finite(value) ? value.toLocaleString(undefined, {maximumFractionDigits: 2}) : "—";
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const link = (title, href) => {
    const a = make("a", "", title); a.href = href; return a;
  };
  const addSvg = (parent, tag, attributes, label) => {
    const node = document.createElementNS(svgNS, tag);
    Object.entries(attributes || {}).forEach(([key, value]) => node.setAttribute(key, value));
    if (label !== undefined) node.textContent = label;
    parent.append(node);
    return node;
  };
  function chartSVG(title, description, width = 640, height = 300) {
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("class", "benchmark-chart");
    svg.setAttribute("role", "group");
    svg.setAttribute("aria-label", title + ". " + description);
    addSvg(svg, "title", {}, title);
    addSvg(svg, "desc", {}, description);
    return svg;
  }
  function card(title, description, href, linkText = "View source table") {
    const article = make("article", "chart-card");
    const head = make("div", "chart-card-head");
    head.append(make("h3", "", title), link(linkText, href));
    article.append(head, make("p", "chart-explanation", description));
    return article;
  }
  function selector(labelText, options, selected) {
    const label = make("label", "chart-select");
    const select = make("select");
    for (const [value, title] of options) select.append(new Option(title, value, false, value === selected));
    label.append(make("span", "", labelText), select);
    return { label, select };
  }
  function metric(row, index) {
    return finite(row[index]?.sort) ? row[index].sort : null;
  }
  function routeRows(table) {
    return table.rows.map((row, index) => {
      return {
        index,
        model: row[0].text,
        host: row[1].text,
        runtime: row[2].text,
        configuration: row[2].detail,
        scores: levels.map((level, effort) => {
          const accuracy = row[4 + effort * 2], speed = row[5 + effort * 2];
          return {
            level,
            accuracy: finite(accuracy?.sort) ? accuracy.sort : null,
            speed: finite(speed?.sort) ? speed.sort : null,
            detail: accuracy?.detail || "",
            state: accuracy?.text || "Unmeasured",
            evidence: accuracy?.href
          };
        })
      };
    });
  }
  function describe(route, score) {
    return `${route.model} · ${route.host} · ${score.level} · ${fmt(score.accuracy)}% · ${fmt(score.speed)} tok/s`;
  }
  function interactiveMark(mark, description, activate) {
    mark.setAttribute("tabindex", "0");
    mark.setAttribute("role", "button");
    mark.setAttribute("aria-label", description);
    addSvg(mark, "title", {}, description);
    mark.addEventListener("focus", activate);
    mark.addEventListener("pointerenter", activate);
    mark.addEventListener("click", activate);
    mark.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        activate();
      }
    });
  }
  function scatter(rows, currentRoute, onSelectRoute) {
    const c = card("Accuracy vs generation speed", "Same 54 questions and total output cap. Select an effort; each point is an independently graded route.", "#intelligence/matched-reasoning-pilot");
    const controls = make("div", "chart-controls");
    const effort = selector("Reasoning", levels.map(v => [v,v]), "Low");
    const arch = selector("System type", [["all","All standalone systems"],["apple","Apple Silicon"],["windows","RTX 3090"]], "all");
    controls.append(effort.label, arch.label);
    const canvas = make("div", "chart-canvas");
    const selected = make("div", "chart-point-summary");
    selected.setAttribute("aria-live", "polite");
    const legend = make("div", "chart-legend");
    legend.append(make("span", "legend-apple", "Apple Silicon"), make("span", "legend-windows", "RTX 3090"), make("span", "legend-frontier", "Pareto frontier"));
    c.append(controls, canvas, legend, selected);
    function refresh() {
      const filtered = rows.flatMap(route => route.scores.filter(score => score.level === effort.select.value && finite(score.accuracy) && finite(score.speed))
        .filter(() => arch.select.value === "all" || (route.host.startsWith("Mac") ? "apple" : "windows") === arch.select.value)
        .map(score => ({route, score})));
      if (!filtered.length) {
        canvas.replaceChildren(make("p", "chart-empty", "No graded routes for this selection yet."));
        selected.replaceChildren();
        return;
      }
      const W=640,H=300,left=55,right=19,top=18,bottom=48;
      const maxSpeed = Math.max(25, Math.ceil(Math.max(...filtered.map(({score}) => score.speed)) / 25) * 25);
      const x = n => left+n/maxSpeed*(W-left-right);
      const y = n => H-bottom-n/100*(H-top-bottom);
      const svg = chartSVG("Normalized pilot accuracy and median generated decode speed",
        "Horizontal axis is tokens per second; vertical axis is percent correct. Focus a measurement for exact model, host, effort and evidence.",W,H);
      for (const n of [0,25,50,75,100]) {
        addSvg(svg,"line",{x1:left,x2:W-right,y1:y(n),y2:y(n),class:"chart-gridline"});
        addSvg(svg,"text",{x:left-9,y:y(n)+4,"text-anchor":"end",class:"chart-axis-text"},`${n}%`);
      }
      for (let tick=0;tick<=4;tick++) {
        const v=maxSpeed*tick/4;
        addSvg(svg,"line",{x1:x(v),x2:x(v),y1:top,y2:H-bottom,class:"chart-gridline"});
        addSvg(svg,"text",{x:x(v),y:H-bottom+18,"text-anchor":"middle",class:"chart-axis-text"},fmt(v));
      }
      addSvg(svg,"text",{x:(left+W-right)/2,y:H-4,"text-anchor":"middle",class:"chart-axis-text"},"Generated decode (tok/s)");
      const frontier = filtered.filter(p => !filtered.some(q => q.score.speed >= p.score.speed && q.score.accuracy >= p.score.accuracy &&
        (q.score.speed > p.score.speed || q.score.accuracy > p.score.accuracy))).sort((a,b) => a.score.speed-b.score.speed);
      if (frontier.length > 1) addSvg(svg,"polyline",{points:frontier.map(p=>`${x(p.score.speed)},${y(p.score.accuracy)}`).join(" "),class:"chart-pareto"});
      function show(point) {
        selected.replaceChildren(make("strong","",describe(point.route,point.score)),
          make("span","",`${point.route.runtime} · ${point.score.detail}`));
        if (point.score.evidence) {
          selected.append(link("Measurement receipt",point.score.evidence));
          const button=window.benchmarkResponseButton?.(point.score.evidence); if(button)selected.append(button);
        }
      }
      for (const point of filtered) {
        const isApple=point.route.host.startsWith("Mac");
        const px=x(point.score.speed),py=y(point.score.accuracy);
        const marker=addSvg(svg,"g",{class:`chart-point ${isApple?"chart-apple":"chart-windows"}`});
        if (isApple) addSvg(marker,"circle",{cx:px,cy:py,r:6});
        else addSvg(marker,"rect",{x:px-5.5,y:py-5.5,width:11,height:11,rx:1});
        interactiveMark(marker,describe(point.route,point.score),()=>{show(point);onSelectRoute(point.route.index);});
      }
      canvas.replaceChildren(svg);
      show(filtered.find(point=>point.route.index===currentRoute()) || frontier[0] || filtered[0]);
    }
    effort.select.addEventListener("change",refresh);
    arch.select.addEventListener("change",refresh);
    refresh();
    return c;
  }
  function barMetric(value, max, className, label) {
    const outer=make("div",`chart-meter ${className}`);
    const track=make("div","chart-meter-track");
    const fill=make("span","chart-meter-fill");
    fill.style.width=`${finite(value)&&max>0?Math.min(100,100*value/max):0}%`;
    track.append(fill);
    outer.append(track,make("strong","",label));
    return outer;
  }
  function reasoningBars(rows, initial) {
    const c=card("Reasoning trade-off", "Compare accuracy and decode separately for the same exact route. Missing and unsupported levels remain explicit.", "#intelligence/matched-reasoning-pilot");
    const route=selector("Model / host / runtime",rows.map(r=>[String(r.index),`${r.model} · ${r.host} · ${r.runtime.split(" · ")[0]}`]),String(initial));
    const content=make("div","reasoning-bars");
    c.append(route.label,content);
    function refresh() {
      const r=rows.find(row=>row.index===Number(route.select.value));
      if (!r) return;
      const maxSpeed=Math.max(1,...r.scores.map(score=>score.speed??0));
      const headings=make("div","reasoning-bar-head");
      headings.append(make("span","","Effort"),make("span","","Accuracy"),make("span","","Decode"));
      content.replaceChildren(make("p","chart-route-config",`${r.runtime} · ${r.configuration??""}`),headings);
      for (const s of r.scores) {
        const row=make("div","reasoning-bar-row");
        row.append(make("strong","",s.level));
        if (!finite(s.accuracy) || !finite(s.speed)) {
          const missing=make("span","reasoning-bar-unmeasured", s.detail?.startsWith("Alias")?s.detail:s.state);
          if (s.detail) missing.title=s.detail;
          row.append(missing,make("span","chart-muted","—"));
        } else {
          row.append(barMetric(s.accuracy,100,"quality-meter",`${fmt(s.accuracy)}%`),
            barMetric(s.speed,maxSpeed,"speed-meter",`${fmt(s.speed)} tok/s`));
          if (s.evidence) {
            const details=make("div","reasoning-bar-detail");
            details.append(make("span","",s.detail),link("Receipt",s.evidence));
            const button=window.benchmarkResponseButton?.(s.evidence);if(button)details.append(button);
            row.append(details);
          }
        }
        content.append(row);
      }
    }
    route.select.addEventListener("change",refresh);
    refresh();
    return {root:c,select:index=>{if (route.select.value!==String(index)){route.select.value=String(index);refresh();}},current:()=>Number(route.select.value)};
  }
  function contextChart(table) {
    const c=card("Context scaling", "Matched warmed standalone Qwen4 prefix test. Decode and exact recall are separate observations; 1M retained less recall.", "#overview/standalone-context-scaling");
    const W=640,H=280,left=52,right=20,top=18,bottom=48;
    const points=table.rows;
    const maxRate=Math.ceil(Math.max(...points.flatMap(row=>[metric(row,2),metric(row,3)]).filter(finite))/25)*25;
    const x=i=>left+i/(points.length-1)*(W-left-right);
    const y=n=>H-bottom-n/maxRate*(H-top-bottom);
    const svg=chartSVG("Matched standalone context scaling","Decode rates at 64K through 1M on Mac A and Mac B, with exact recall shown in each point label.",W,H);
    for (let i=0;i<=4;i++) {
      const n=maxRate*i/4;
      addSvg(svg,"line",{x1:left,x2:W-right,y1:y(n),y2:y(n),class:"chart-gridline"});
      addSvg(svg,"text",{x:left-8,y:y(n)+4,"text-anchor":"end",class:"chart-axis-text"},fmt(n));
    }
    points.forEach((row,i)=>addSvg(svg,"text",{x:x(i),y:H-bottom+20,"text-anchor":"middle",class:"chart-axis-text"},row[0].text));
    const summary=make("div","chart-point-summary");
    summary.setAttribute("aria-live","polite");
    for (const [column,name,cls] of [[2,"Mac A","chart-apple"],[3,"Mac B","chart-windows"]]) {
      const valid=points.map((row,i)=>({row,i,v:metric(row,column)})).filter(p=>finite(p.v));
      addSvg(svg,"polyline",{points:valid.map(p=>`${x(p.i)},${y(p.v)}`).join(" "),class:`chart-context-line ${cls}`});
      for (const p of valid) {
        const mark=addSvg(svg,"g",{class:`chart-point ${cls}`});
        addSvg(mark,"circle",{cx:x(p.i),cy:y(p.v),r:5});
        const desc=`${name} · ${p.row[0].text} · ${fmt(p.v)} tok/s · recall ${p.row[4].text}`;
        interactiveMark(mark,desc,()=>{summary.textContent=desc;});
      }
    }
    addSvg(svg,"text",{x:(left+W-right)/2,y:H-4,"text-anchor":"middle",class:"chart-axis-text"},"Configured context tier");
    const legend=make("div","chart-legend");
    legend.append(make("span","legend-apple","Mac A"),make("span","legend-windows","Mac B"));
    summary.textContent="512K: both Macs 6/6 exact recalls. Focus any point for decode and recall.";
    c.append(svg,legend,summary);
    return c;
  }
  function runtimeChart(table) {
    const c=card("Serving-runtime comparison", "Historical matched Qwen4 shared-code workload on Apple Silicon. The latest daily qualification runs separately using both Macs and both RTX 3090 systems.", "#serving-runtimes");
    const input=selector("Input size",[[1,"649 tokens"],[2,"2,791 tokens"],[3,"9,722 tokens"]],"3");
    const plot=make("div","runtime-bars");
    c.append(input.label,plot);
    function refresh() {
      const col=Number(input.select.value);
      const rows=table.rows.filter(r=>finite(metric(r,col))).sort((a,b)=>metric(b,col)-metric(a,col));
      const max=Math.max(1,...rows.map(r=>metric(r,col)));
      plot.replaceChildren();
      for (const row of rows) {
        const item=make("div","runtime-bar-row");
        item.append(make("span","",row[0].text),barMetric(metric(row,col),max,"speed-meter",`${fmt(metric(row,col))} tok/s`));
        plot.append(item);
      }
    }
    input.select.addEventListener("change",refresh);
    refresh();
    c.append(link("Daily runtime qualification rules", "https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/docs/daily-runtime-qualification.md"));
    return c;
  }
  function nativeHeatmap(table) {
    const c=card("Native Hermes task capability", "Each color cell contains the actual rubric score out of 100, with independent accepted tests. Missing cells remain ungraded. Choose a host to inspect local and cloud reference runs.", "#intelligence/native-hermes-intelligence");
    const hosts=[...new Set(table.rows.map(r=>r[1].text))];
    const filter=selector("Host / reference",hosts.map(h=>[h,h]),hosts.includes("Mac B")?"Mac B":hosts[0]);
    const canvas=make("div","native-heatmap-overflow");
    canvas.setAttribute("tabindex","0");
    canvas.setAttribute("role","region");
    canvas.setAttribute("aria-label","Native capability heatmap");
    c.append(filter.label,canvas);
    function refresh() {
      const matrix=make("table","native-heatmap");
      const cap=make("caption","visually-hidden",`Native capability scores for ${filter.select.value}`);
      matrix.append(cap);
      const head=matrix.createTHead().insertRow();
      for (const label of ["Model / effort","Code","Agentic","Search","Trouble","Image","Dashboard","Object"]) {
        const th=make("th","",label);th.scope="col";head.append(th);
      }
      const body=matrix.createTBody();
      for (const r of table.rows.filter(row=>row[1].text===filter.select.value)) {
        const row=body.insertRow();
        const th=make("th","",r[0].text);
        th.scope="row";th.append(make("span","chart-muted",r[3].text));
        row.append(th);
        for (let i=8;i<=14;i++) {
          const score=r[i], n=metric(r,i);
          const td=make("td", finite(n)?"heat-score":"heat-ungraded");
          if (finite(n)) {
            td.style.setProperty("--score",String(n));
            td.append(score.href?link(fmt(n),score.href):document.createTextNode(fmt(n)));
            if(score.href){const button=window.benchmarkResponseButton?.(score.href);if(button)td.append(button);}
          } else td.textContent="—";
          if (score.detail) td.title=score.detail;
          row.append(td);
        }
      }
      canvas.replaceChildren(matrix);
    }
    filter.select.addEventListener("change",refresh);
    refresh();
    return c;
  }
  function delegationCards(table) {
    const section=make("section","task-delegation");
    const head=make("div","chart-card-head");
    const links=make("nav","task-delegation-links");
    links.append(link("Platform comparison","#intelligence/local-delegation-by-task"),
      link("All four host results","#intelligence/local-delegation-hosts"));
    head.append(make("h3","","Local delegation by task"),links);
    section.append(head,make("p","chart-explanation","Each platform independently selects the highest verified native task grade, then lower recorded wall time among equal grades. Historical per-call prompt medians were approximately 108K–112K tokens; use 64K routes for bounded delegation and retain the paid reference when validated scope or context is exceeded."),
      make("p","task-availability-note","Windows RTX 3090 A/B are the persistent pool. Evaluate macOS hosts when reachable and idle. Unavailable hosts remain pending; independent work continues. Mac C is historical."));

    function outputControl(candidate,label) {
      if(!candidate?.href)return null;
      const button=window.benchmarkResponseButton?.(candidate.href);
      if(button){button.textContent=label;return button;}
      return link("Exact receipt",candidate.href);
    }
    function candidateBlock(label,candidate,compact=false) {
      const block=make("div",compact?"task-host-candidate":"task-platform-candidate");
      const title=make("div","task-platform-title");
      title.append(make("strong","",label),make("strong","task-card-score",candidate?.grade||"Pending"));
      block.append(title);
      if(!candidate) {
        block.append(make("p","task-pending","No verified native acceptance on this fixture."));
        return block;
      }
      block.append(make("strong","task-card-route",candidate.model));
      if(!compact)block.append(make("p","chart-muted",candidate.host));
      if(candidate.status==="direct_fixture_only_native_pending")block.append(make("p","task-pending","Direct fixture only · native qualification pending."));
      else if(candidate.status==="recorded_native_fixture_grade_with_omissions")block.append(make("p","chart-muted","Verified grade with rubric omissions."));
      const timing=[];
      if(finite(candidate.wall_s))timing.push(`${fmt(candidate.wall_s)}s wall`);
      if(finite(candidate.decode_tok_s))timing.push(`${fmt(candidate.decode_tok_s)} tok/s`);
      if(timing.length)block.append(make("p","task-card-timing",timing.join(" · ")));
      const control=outputControl(candidate,"Inspect local output");
      if(control)block.append(control);
      return block;
    }
    function group(tasks) {
      const grid=make("div","task-delegation-grid");
      for(const task of tasks) {
        const card=make("article","task-delegation-card");
        card.append(make("h4","task-card-heading",task.task));
        const candidates=Object.values(task.platform_candidates);
        const pair=make("div","task-platform-pair");
        for(const platform of candidates)pair.append(candidateBlock(platform.label,platform.candidate));
        card.append(pair);
        const rubric=make("details","task-rubric");
        rubric.append(make("summary","","Scope & criteria"),make("p","chart-muted",task.scope));
        const criteria=[...new Set(candidates.flatMap(p=>p.candidate?.criteria?.map(c=>c.name).filter(Boolean)||[]))];
        if(criteria.length)rubric.append(make("p","chart-muted",criteria.join("; ")));
        card.append(rubric);
        const refs=make("div","task-card-refs");
        if(task.references.astra.text!=="No matched cloud trial") {
          for(const [label,cell] of [["Astra 6.3",task.references.astra],["Fable 5.2",task.references.fable]]) {
            const value=finite(cell.sort)?`${fmt(cell.sort)}/100`:cell.text;
            refs.append(cell.href?link(`${label}: ${value}`,cell.href):make("span","",`${label}: ${value}`));
            if(cell.href){const button=window.benchmarkResponseButton?.(cell.href);if(button){button.textContent=`Inspect ${label}`;refs.append(button);}}
          }
        } else refs.append(make("span","chart-muted","No same-fixture cloud baseline"));
        card.append(refs);
        const hosts=make("details","task-hosts");
        hosts.append(make("summary","","Individual host results"));
        for(const [host,candidate] of Object.entries(task.host_candidates))hosts.append(candidateBlock(host,candidate,true));
        hosts.append(link("Full four-host evidence table","#intelligence/local-delegation-hosts"));
        card.append(hosts);
        grid.append(card);
      }
      return grid;
    }
    const tasks=table.task_candidates||[];
    section.append(group(tasks.slice(0,7)));
    const operational=make("details","dashboard-secondary");
    operational.append(make("summary","","Additional fleet, diagnostics, storage and CUA workflows"),group(tasks.slice(7)));
    section.append(operational);
    return section;
  }
  window.renderBenchmarkDashboard = function(container, intelligence, overview) {
    const matching=intelligence.tables.find(t=>t.id==="matched-reasoning-pilot");
    if (!matching) return;
    const rows=routeRows(matching).filter(r=>r.scores.some(s=>finite(s.accuracy)));
    const coverage=matching.coverage;
    const counts=coverage.current_statuses;
    const metrics=make("div","dashboard-kpis");
    for (const [value,label] of [[counts.measured??0,"Verified effort cells"],[coverage.current_routes,"Exact model/runtime routes"],[counts.pending??0,"Pending effort cells"],[(counts.unsupported??0)+(counts.blocked??0)+(counts.aliased??0),"Unsupported / aliased / blocked"]]) {
      const box=make("div","dashboard-kpi");
      box.append(make("strong","",fmt(value)),make("span","",label));
      metrics.append(box);
    }
    container.append(metrics);
    if (rows.length) {
      const primary=make("div","dashboard-primary");
      const bars=reasoningBars(rows,rows[0].index);
      const points=scatter(rows,bars.current,bars.select);
      primary.append(points,bars.root);
      container.append(primary);
    }
    const delegation=intelligence.tables.find(t=>t.id==="local-delegation-by-task");
    if(delegation)container.append(delegationCards(delegation));
    const disclosure=make("details","dashboard-secondary");
    disclosure.append(make("summary","","Explore context, runtime and native capability comparisons"));
    const more=make("div","dashboard-secondary-grid");
    const context=overview?.tables.find(t=>t.id==="standalone-context-scaling");
    const runtime=overview?.tables.find(t=>t.id==="matched-qwen4-runtimes");
    const native=intelligence.tables.find(t=>t.id==="native-hermes-intelligence");
    if(context) more.append(contextChart(context));
    if(runtime) more.append(runtimeChart(runtime));
    if(native) more.append(nativeHeatmap(native));
    disclosure.append(more);
    container.append(disclosure);
  };
})();
