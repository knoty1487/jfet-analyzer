(() => {
  const CASES = window.__CASES__ || {};
  const DEFAULTS = window.__DEFAULTS__ || {};

  const el = (id) => document.getElementById(id);
  const caseSelect = el('caseSelect');
  const statusBadge = el('statusBadge');
  const messageBox = el('messageBox');

  const inputIds = ['vdd','rd','rs','rg','r1','r2','idss','vp','vt','k','vgg'];
  const fields = {
    vgg: el('field-vgg'), r1: el('field-r1'), r2: el('field-r2'), rg: el('field-rg'),
    idss: el('field-idss'), vp: el('field-vp'), vt: el('field-vt'), k: el('field-k')
  };

  const num = (id) => {
    const v = parseFloat(el(id).value);
    return Number.isFinite(v) ? v : 0;
  };
  const fmt = (v, d=4) => (v === null || v === undefined || Number.isNaN(v)) ? '-' : Number(v).toFixed(d).replace(/\.?0+$/,'');
  const fmtSmart = (v) => {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return '-';
    const n = Number(v);
    const abs = Math.abs(n);
    if (abs >= 100) return n.toFixed(2).replace(/\.?0+$/,'');
    if (abs >= 10) return n.toFixed(3).replace(/\.?0+$/,'');
    return n.toFixed(4).replace(/\.?0+$/,'');
  };

  function populateCases() {
    caseSelect.innerHTML = '';
    Object.keys(CASES).forEach((key) => {
      const o = document.createElement('option');
      o.value = key;
      o.textContent = `${key} — ${CASES[key].label}`;
      caseSelect.appendChild(o);
    });
    caseSelect.value = 'EE02';
  }

  function getCase() { return caseSelect.value; }
  function meta() { return CASES[getCase()] || {device:'jfet', bias:'self', label:''}; }

  function setDefaultsForCase(caseKey) {
    const d = DEFAULTS[caseKey] || {};
    inputIds.forEach(id => { if (el(id) && d[id] !== undefined) el(id).value = d[id]; });
  }

  function updateVisibility() {
    const m = meta();
    const isDepletion = (m.device === 'jfet' || m.device === 'dmos');
    const isEmos = m.device === 'emos';
    const isDivider = m.bias === 'divider';
    const isFixed = m.bias === 'fixed';
    const isSelf = m.bias === 'self';
    const isFeedback = m.bias === 'feedback';

    fields.vgg.classList.toggle('hidden', !isFixed);
    fields.r1.classList.toggle('hidden', !isDivider);
    fields.r2.classList.toggle('hidden', !isDivider);
    // RG relevant for self/fixed/feedback as concept; keep visible but note
    fields.rg.classList.toggle('hidden', isDivider);
    fields.idss.classList.toggle('hidden', !isDepletion);
    fields.vp.classList.toggle('hidden', !isDepletion);
    fields.vt.classList.toggle('hidden', !isEmos);
    fields.k.classList.toggle('hidden', !isEmos);

    // RS meaningfulness: fixed can be 0, feedback is 0/source grounded
    el('rs').disabled = isFeedback; // feedback case uses source grounded
    if (isFeedback) el('rs').value = 0;

    el('devicePill').textContent = m.device === 'jfet' ? 'N-channel JFET' : m.device === 'dmos' ? 'N-channel d-MOSFET' : 'N-channel e-MOSFET';
    el('biasPill').textContent = ({fixed:'Fixed Bias', self:'Self-Bias', divider:'Voltage-Divider Bias', feedback:'Drain-Feedback Bias'})[m.bias] || m.bias;
    el('caseHint').textContent = m.label + (isFeedback ? ' — gate ต่อ drain ผ่าน RG, source ลงกราวด์' : isSelf ? ' — VG≈0 ผ่าน RG, source มี RS' : isDivider ? ' — VG จาก R1/R2, source มี RS' : ' — กำหนด VG โดยตรง, source กราวด์ (ค่าเริ่มต้น)');
    renderSchematic();
  }

  function gatherParams() {
    const p = {};
    inputIds.forEach(id => p[id] = num(id));
    // enforce feedback source grounded
    if (meta().bias === 'feedback') p.rs = 0;
    return p;
  }

  function setStatus(status) {
    const b = statusBadge;
    b.className = 'status-badge ' + (status === 'valid' ? 'good' : status === 'warning' ? 'warn' : status === 'invalid' || status === 'error' ? 'bad' : 'neutral');
    b.textContent = status === 'valid' ? 'VALID (Saturation)' : status === 'warning' ? 'WARNING / Not reliable' : status === 'cutoff' ? 'CUTOFF' : status === 'invalid' ? 'INVALID INPUT' : 'READY';
  }

  function setMessage(text, kind='info') {
    messageBox.className = 'message ' + kind;
    messageBox.textContent = text;
  }

  function setMetrics(r) {
    el('m-idq').textContent = fmtSmart(r.idq_ma);
    el('m-vgsq').textContent = fmtSmart(r.vgsq_v);
    el('m-vdsq').textContent = fmtSmart(r.vdsq_v);
    el('m-vg').textContent = fmtSmart(r.vg_v);
    el('m-vs').textContent = fmtSmart(r.vs_v);
    el('m-vd').textContent = fmtSmart(r.vd_v);
    el('eq-device').textContent = r.equation || '-';
    el('eq-bias').textContent = r.bias_equation || '-';
    el('eq-region').textContent = r.region || r.status || '-';
  }

  // ---------------------- Schematic SVG ----------------------
  function renderSchematic() {
    const m = meta();
    const p = gatherParams();
    const wrap = el('schematicWrap');
    wrap.innerHTML = makeSchematicSVG(m.device, m.bias, p, lastResult);
    el('schematicTitle').textContent = `${m.label} — Circuit`;
    el('schematicTag').textContent = m.device === 'jfet' ? 'JFET (N)' : m.device === 'dmos' ? 'd-MOSFET (N)' : 'e-MOSFET (N)';
    const notes = {
      fixed: 'Fixed bias: กำหนด VG จากแหล่ง bias, source ลงกราวด์ (อ้างอิง). Q-point เปลี่ยนเมื่อ VG/VDD/RD/พารามิเตอร์อุปกรณ์เปลี่ยน.',
      self: 'Self-bias: gate ลงกราวด์ผ่าน RG (IG≈0) ทำให้ VG≈0 และ VGS = -ID·RS. RS ให้ negative feedback เลือกจุดทำงาน.',
      divider: 'Voltage divider: VG = VDD·R2/(R1+R2), VGS = VG - ID·RS. divider ทำให้ VG ค่อนข้างนิ่ง.',
      feedback: 'Drain-feedback: gate ต่อ drain ผ่าน RG (IG≈0) ทำให้ VGS≈VD = VDD - ID·RD. เป็น feedback จาก drain กลับมา gate.'
    };
    el('schematicNote').textContent = notes[m.bias] || '';
  }

  function makeSchematicSVG(device, bias, p, r) {
    const W = 760, H = 420;
    const navy='#173a5a', line='#5f7f95', teal='#0a7f72', wireCol='#385d78', accent='#d8892a';
    const lbl = (x,y,t,anchor='middle',size=13,fill=navy,weight=600)=>`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${fill}" font-weight="${weight}" font-family="IBM Plex Sans Thai, sans-serif">${t}</text>`;
    const sLbl = (x,y,t,anchor='middle',size=12,fill='#5e7488',weight=500)=>`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${fill}" font-weight="${weight}" font-family="IBM Plex Sans Thai, sans-serif">${t}</text>`;

    // layout anchor points
    const cx = 430, cy = 210; // transistor center
    // transistor geometry
    const chX = cx; // channel vertical line x
    const chTop = cy - 45, chBot = cy + 45;
    const gateX = cx - 38;
    const drainY = chTop + 10;
    const sourceY = chBot - 10;
    const gateY = cy;
    const drainX = chX + 28;
    const sourceX = chX + 28;

    // device drawing
    function drawDevice() {
      let s = '';
      // channel
      if (device === 'emos') {
        // enhancement: broken channel
        s += `<line x1="${chX}" y1="${chTop}" x2="${chX}" y2="${chTop+25}" stroke="${navy}" stroke-width="3" stroke-linecap="round"/>`;
        s += `<line x1="${chX}" y1="${cy-12}" x2="${chX}" y2="${cy+12}" stroke="${navy}" stroke-width="3" stroke-linecap="round"/>`;
        s += `<line x1="${chX}" y1="${chBot-25}" x2="${chX}" y2="${chBot}" stroke="${navy}" stroke-width="3" stroke-linecap="round"/>`;
        // gate plate (separated)
        s += `<line x1="${gateX+8}" y1="${chTop+6}" x2="${gateX+8}" y2="${chBot-6}" stroke="${navy}" stroke-width="3" stroke-linecap="round"/>`;
        s += `<line x1="${gateX+8}" y1="${gateY}" x2="${gateX-18}" y2="${gateY}" stroke="${wireCol}" stroke-width="2.5"/>`;
        // body arrow (n-channel, pointing in toward channel)
        s += `<line x1="${chX}" y1="${cy}" x2="${chX+18}" y2="${cy}" stroke="${navy}" stroke-width="2"/>`;
        s += `<path d="M ${chX+10} ${cy-5} L ${chX+2} ${cy} L ${chX+10} ${cy+5}" fill="none" stroke="${navy}" stroke-width="2"/>`;
        // body connection to source side
        s += `<line x1="${chX+18}" y1="${cy}" x2="${chX+18}" y2="${sourceY}" stroke="${navy}" stroke-width="2"/>`;
      } else if (device === 'dmos') {
        // depletion: solid channel
        s += `<line x1="${chX}" y1="${chTop}" x2="${chX}" y2="${chBot}" stroke="${navy}" stroke-width="3.2" stroke-linecap="round"/>`;
        s += `<line x1="${gateX+8}" y1="${chTop+6}" x2="${gateX+8}" y2="${chBot-6}" stroke="${navy}" stroke-width="3" stroke-linecap="round"/>`;
        s += `<line x1="${gateX+8}" y1="${gateY}" x2="${gateX-18}" y2="${gateY}" stroke="${wireCol}" stroke-width="2.5"/>`;
        s += `<line x1="${chX}" y1="${cy}" x2="${chX+18}" y2="${cy}" stroke="${navy}" stroke-width="2"/>`;
        s += `<path d="M ${chX+10} ${cy-5} L ${chX+2} ${cy} L ${chX+10} ${cy+5}" fill="none" stroke="${navy}" stroke-width="2"/>`;
        s += `<line x1="${chX+18}" y1="${cy}" x2="${chX+18}" y2="${sourceY}" stroke="${navy}" stroke-width="2"/>`;
      } else { // jfet
        // JFET: channel line and gate junction arrow pointing IN (n-channel)
        s += `<line x1="${chX}" y1="${chTop}" x2="${chX}" y2="${chBot}" stroke="${navy}" stroke-width="3.4" stroke-linecap="round"/>`;
        s += `<line x1="${gateX-18}" y1="${gateY}" x2="${chX}" y2="${gateY}" stroke="${wireCol}" stroke-width="2.5"/>`;
        // arrow pointing inward to channel (n-channel JFET)
        s += `<path d="M ${gateX+2} ${gateY-6} L ${chX-2} ${gateY} L ${gateX+2} ${gateY+6}" fill="none" stroke="${navy}" stroke-width="2.2"/>`;
      }
      // drain/source leads
      s += `<line x1="${chX}" y1="${drainY}" x2="${drainX}" y2="${drainY}" stroke="${navy}" stroke-width="2.5"/>`;
      s += `<line x1="${chX}" y1="${sourceY}" x2="${sourceX}" y2="${sourceY}" stroke="${navy}" stroke-width="2.5"/>`;
      // terminal dots
      s += `<circle cx="${drainX}" cy="${drainY}" r="3" fill="${navy}"/>`;
      s += `<circle cx="${sourceX}" cy="${sourceY}" r="3" fill="${navy}"/>`;
      s += `<circle cx="${gateX-18}" cy="${gateY}" r="3" fill="${navy}"/>`;
      // labels
      s += lbl(gateX-28, gateY+5, 'G', 'end', 14, teal);
      s += lbl(drainX+12, drainY-8, 'D', 'start', 14, teal);
      s += lbl(sourceX+12, sourceY+18, 'S', 'start', 14, teal);
      // device type label
      const dtype = device==='jfet'?'N-JFET':device==='dmos'?'N d-MOSFET':'N e-MOSFET';
      s += sLbl(cx-5, chBot+28, dtype, 'middle', 12, '#6a8297');
      return s;
    }

    function resistor(x1,y1,x2,y2,label,val,orient='v') {
      if (orient === 'h' && x1 > x2) { const t=x1; x1=x2; x2=t; }
      if (orient === 'v' && y1 > y2) { const t=y1; y1=y2; y2=t; }
      let s = `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${wireCol}" stroke-width="2.5"/>`;
      const mx=(x1+x2)/2, my=(y1+y2)/2;
      if (orient==='v') {
        const h = Math.abs(y2-y1), boxH=44, boxW=18, top=my-boxH/2, bot=my+boxH/2;
        s += `<line x1="${x1}" y1="${y1}" x2="${x1}" y2="${top}" stroke="${wireCol}" stroke-width="2.5"/>`;
        s += `<rect x="${mx-boxW/2}" y="${top}" width="${boxW}" height="${boxH}" rx="3" fill="#f7fbfd" stroke="${navy}" stroke-width="2"/>`;
        s += `<line x1="${x2}" y1="${bot}" x2="${x2}" y2="${y2}" stroke="${wireCol}" stroke-width="2.5"/>`;
        s += lbl(mx+22, my-7, label, 'start', 13, navy);
        s += sLbl(mx+22, my+16, val, 'start', 11);
      } else {
        const w = Math.abs(x2-x1), boxW=44, boxH=18, left=mx-boxW/2, right=mx+boxW/2;
        s += `<line x1="${x1}" y1="${y1}" x2="${left}" y2="${y1}" stroke="${wireCol}" stroke-width="2.5"/>`;
        s += `<rect x="${left}" y="${my-boxH/2}" width="${boxW}" height="${boxH}" rx="3" fill="#f7fbfd" stroke="${navy}" stroke-width="2"/>`;
        s += `<line x1="${right}" y1="${y2}" x2="${x2}" y2="${y2}" stroke="${wireCol}" stroke-width="2.5"/>`;
        s += lbl(mx, my-16, label, 'middle', 13, navy);
        s += sLbl(mx, my+28, val, 'middle', 11);
      }
      return s;
    }

    function ground(x,y) {
      return `<line x1="${x}" y1="${y}" x2="${x}" y2="${y+12}" stroke="${wireCol}" stroke-width="2.5"/>
        <line x1="${x-18}" y1="${y+12}" x2="${x+18}" y2="${y+12}" stroke="${navy}" stroke-width="2.5"/>
        <line x1="${x-11}" y1="${y+18}" x2="${x+11}" y2="${y+18}" stroke="${navy}" stroke-width="2"/>
        <line x1="${x-5}" y1="${y+24}" x2="${x+5}" y2="${y+24}" stroke="${navy}" stroke-width="1.8"/>`;
    }
    function vddNode(x,y,labelText) {
      return `<line x1="${x}" y1="${y}" x2="${x}" y2="${y+14}" stroke="${wireCol}" stroke-width="2.5"/>
        <line x1="${x-16}" y1="${y}" x2="${x+16}" y2="${y}" stroke="${navy}" stroke-width="2.5"/>
        ${lbl(x, y-8, labelText, 'middle', 13, '#b24a2c',700)}`;
    }
    function dot(x,y){ return `<circle cx="${x}" cy="${y}" r="3.5" fill="${wireCol}"/>`; }
    function wire(x1,y1,x2,y2){ return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${wireCol}" stroke-width="2.5" stroke-linecap="round"/>`; }
    function arrowDown(x,y,len){ return `<line x1="${x}" y1="${y}" x2="${x}" y2="${y+len}" stroke="${accent}" stroke-width="1.8"/><path d="M ${x-4} ${y+len-6} L ${x} ${y+len} L ${x+4} ${y+len-6}" fill="none" stroke="${accent}" stroke-width="1.8"/>`; }

    // common points
    const dNodeX = drainX, dNodeY = drainY;
    const sNodeX = sourceX, sNodeY = sourceY;
    const gNodeX = gateX-18, gNodeY = gateY;
    const topRailY = 45;
    const botRailY = 365;
    const vddX = dNodeX; // top of RD

    let out = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="FET bias circuit schematic">
      <defs>
        <style>
          .sv{font-family:"IBM Plex Sans Thai",sans-serif}
        </style>
      </defs>
      <rect x="0" y="0" width="${W}" height="${H}" rx="10" fill="#fbfdff"/>
      <rect x="10" y="10" width="${W-20}" height="${H-20}" rx="8" fill="none" stroke="#e6edf2"/>`;

    // title small
    out += sLbl(24, 30, `Case ${meta().case || getCaseLabelOnly()} • ${device.toUpperCase()} ${bias}`, 'start', 12, '#7a8ea1');

    // VDD
    out += vddNode(vddX, topRailY, `VDD = ${fmtSmart(p.vdd)} V`);
    // RD
    out += resistor(vddX, topRailY+14, vddX, dNodeY-10, 'RD', `${fmtSmart(p.rd)} kΩ`, 'v');
    out += wire(vddX, dNodeY-10, vddX, dNodeY);
    out += wire(vddX, dNodeY, dNodeX, dNodeY);

    // device
    out += drawDevice();

    // source / RS / ground depending bias
    if (bias === 'feedback') {
      // source directly to ground
      out += wire(sNodeX, sNodeY, sNodeX, botRailY);
      out += ground(sNodeX, botRailY);
      // drain-feedback: gate <- RG <- drain node, routed below the device
      // with a wire hop where it crosses the source ground conductor (no connection).
      const gLineX = 170;
      const fbY = 292;
      out += dot(vddX, dNodeY);
      out += wire(vddX, dNodeY, 620, dNodeY);
      out += wire(620, dNodeY, 620, fbY);
      out += wire(620, fbY, 480, fbY);
      // hop over the vertical source line at x = sNodeX
      out += `<path d="M 480 ${fbY} L ${sNodeX+10} ${fbY} A 10 10 0 0 0 ${sNodeX-10} ${fbY} L 424 ${fbY}" fill="none" stroke="${wireCol}" stroke-width="2.5" stroke-linecap="round"/>`;
      out += resistor(424, fbY, 244, fbY, 'RG', `${fmtSmart(p.rg)} kΩ`, 'h');
      out += wire(244, fbY, gLineX, fbY);
      out += wire(gLineX, fbY, gLineX, gNodeY);
      out += wire(gLineX, gNodeY, gNodeX, gNodeY);
      out += lbl(gLineX-8, gNodeY-10, `VG≈VD (IG≈0)`, 'end', 11, '#7a5a1a');
    } else if (bias === 'fixed') {
      // source to ground (RS usually 0 but show if >0)
      if (Math.abs(p.rs) > 1e-9) {
        out += wire(sNodeX, sNodeY, sNodeX, sNodeY+10);
        out += resistor(sNodeX, sNodeY+10, sNodeX, botRailY, 'RS', `${fmtSmart(p.rs)} kΩ`, 'v');
      } else {
        out += wire(sNodeX, sNodeY, sNodeX, botRailY);
      }
      out += ground(sNodeX, botRailY);
      // gate to VGG source (left)
      const gLineX = 170;
      out += wire(gNodeX, gNodeY, gLineX, gNodeY);
      // RG optional
      out += resistor(gLineX, gNodeY, gLineX, botRailY-60, 'RG', `${fmtSmart(p.rg)} kΩ`, 'v');
      // VGG source symbol
      const vgY = botRailY-60;
      out += wire(gLineX, vgY, gLineX, vgY+10);
      out += `<line x1="${gLineX-18}" y1="${vgY+10}" x2="${gLineX+18}" y2="${vgY+10}" stroke="${navy}" stroke-width="2"/>`;
      out += `<line x1="${gLineX-12}" y1="${vgY+18}" x2="${gLineX+12}" y2="${vgY+18}" stroke="${navy}" stroke-width="2"/>`;
      out += `<line x1="${gLineX}" y1="${vgY+18}" x2="${gLineX}" y2="${vgY+30}" stroke="${wireCol}" stroke-width="2.5"/>`;
      out += ground(gLineX, vgY+30);
      out += lbl(gLineX-28, vgY+18, `VGG=${fmtSmart(p.vgg)}V`, 'end', 12, '#b24a2c',700);
      out += sLbl(gLineX-28, gNodeY-8, `VGS = VGG`, 'end', 11);
    } else if (bias === 'self') {
      // source to RS to ground
      out += wire(sNodeX, sNodeY, sNodeX, sNodeY+10);
      out += resistor(sNodeX, sNodeY+10, sNodeX, botRailY, 'RS', `${fmtSmart(p.rs)} kΩ`, 'v');
      out += ground(sNodeX, botRailY);
      // gate to RG to ground
      const gLineX = 170;
      out += wire(gNodeX, gNodeY, gLineX, gNodeY);
      out += resistor(gLineX, gNodeY, gLineX, botRailY, 'RG', `${fmtSmart(p.rg)} kΩ`, 'v');
      out += ground(gLineX, botRailY);
      out += sLbl(gLineX-28, gNodeY-8, `VG≈0V (IG≈0)`, 'end', 11);
    } else if (bias === 'divider') {
      // source to RS to ground
      out += wire(sNodeX, sNodeY, sNodeX, sNodeY+10);
      out += resistor(sNodeX, sNodeY+10, sNodeX, botRailY, 'RS', `${fmtSmart(p.rs)} kΩ`, 'v');
      out += ground(sNodeX, botRailY);
      // divider: R1 from VDD to gate node, R2 from gate node to ground
      const gLineX = 170;
      out += wire(gNodeX, gNodeY, gLineX, gNodeY);
      out += dot(gLineX, gNodeY);
      // R1 up
      out += wire(gLineX, gNodeY, gLineX, gNodeY-20);
      out += resistor(gLineX, gNodeY-20, gLineX, topRailY+14, 'R1', `${fmtSmart(p.r1)} kΩ`, 'v');
      out += wire(gLineX, topRailY+14, gLineX, topRailY);
      out += wire(gLineX, topRailY, vddX, topRailY);
      out += dot(vddX, topRailY+14);
      // R2 down
      out += wire(gLineX, gNodeY, gLineX, gNodeY+20);
      out += resistor(gLineX, gNodeY+20, gLineX, botRailY, 'R2', `${fmtSmart(p.r2)} kΩ`, 'v');
      out += ground(gLineX, botRailY);
      const vgCalc = (p.r1+p.r2)>0 ? (p.vdd*p.r2/(p.r1+p.r2)) : NaN;
      out += sLbl(gLineX-28, gNodeY-8, `VG=${fmtSmart(vgCalc)}V`, 'end', 11, '#7a5a1a');
    }

    // node voltage annotations (from result)
    if (r && r.ok && r.status !== 'invalid') {
      const q = r;
      const box = (x,y,text,anchor='start') => {
        const w = text.length*6.2+14;
        const bx = anchor==='end'?x-w:anchor==='middle'?x-w/2:x;
        return `<rect x="${bx}" y="${y-12}" width="${w}" height="20" rx="5" fill="#fff8e8" stroke="#ecd59a"/>
          <text x="${bx+w/2}" y="${y+2}" text-anchor="middle" font-size="11" fill="#8a5a12" font-weight="700" font-family="IBM Plex Sans Thai,sans-serif">${text}</text>`;
      };
      out += box(dNodeX+18, dNodeY-22, `VD=${fmtSmart(q.vd_v)}V`);
      out += box(sNodeX+18, sNodeY+30, `VS=${fmtSmart(q.vs_v)}V`);
      out += box(gNodeX-10, gNodeY-24, `VG=${fmtSmart(q.vg_v)}V`, 'end');
      // Q summary
      out += `<rect x="${W-250}" y="${H-92}" width="226" height="72" rx="10" fill="#f0faf8" stroke="#bfe2d8"/>`;
      out += lbl(W-137, H-72, 'Q-point (computed)', 'middle', 11, '#1f6f60',700);
      out += sLbl(W-137, H-50, `IDQ=${fmtSmart(q.idq_ma)} mA   VGSQ=${fmtSmart(q.vgsq_v)} V`, 'middle', 11, '#245f54');
      out += sLbl(W-137, H-28, `VDSQ=${fmtSmart(q.vdsq_v)} V   (${q.status})`, 'middle', 11, '#245f54');
    } else {
      out += `<rect x="${W-250}" y="${H-78}" width="226" height="54" rx="10" fill="#f7fafc" stroke="#dbe7ef"/>`;
      out += sLbl(W-137, H-48, 'กดคำนวณเพื่อแสดง Q-point บนวงจร', 'middle', 11, '#6b8297');
    }

    out += `</svg>`;
    return out;
  }

  function getCaseLabelOnly(){ return caseSelect.value; }

  // ---------------------- Charts ----------------------
  let transferChart = null;
  let loadChart = null;

  // Draw dashed guides + coordinate label at Q-point so the intersection is easy to read.
  const qGuidePlugin = {
    id: 'qGuides',
    afterDatasetsDraw(chart, _args, opts) {
      const q = opts && opts.q;
      if (!q) return;
      const xScale = chart.scales.x, yScale = chart.scales.y;
      const px = xScale.getPixelForValue(q.x), py = yScale.getPixelForValue(q.y);
      const area = chart.chartArea;
      if (px < area.left || px > area.right || py < area.top || py > area.bottom) return;
      const ctx = chart.ctx;
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = 'rgba(23,58,90,0.45)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(px, area.bottom); ctx.lineTo(px, py); ctx.lineTo(area.left, py);
      ctx.stroke();
      ctx.setLineDash([]);
      const text = `Q (${fmtSmart(q.x)}, ${fmtSmart(q.y)})`;
      ctx.font = '700 12px "IBM Plex Sans Thai", sans-serif';
      const tw = ctx.measureText(text).width;
      let lx = px + 12, ly = py - 16;
      if (lx + tw + 10 > area.right) lx = px - tw - 20;
      if (ly - 14 < area.top) ly = py + 24;
      ctx.fillStyle = 'rgba(255,255,255,0.94)';
      ctx.strokeStyle = '#bcd3e0';
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(lx - 6, ly - 14, tw + 12, 20, 5);
      else ctx.rect(lx - 6, ly - 14, tw + 12, 20);
      ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#173a5a';
      ctx.fillText(text, lx, ly);
      ctx.restore();
    }
  };
  Chart.register(qGuidePlugin);

  function makeChart(ctx, config) { return new Chart(ctx, config); }

  function buildTransferChart(data) {
    const ctx = el('transferChart').getContext('2d');
    const pts = data.transfer_curve || [];
    const bias = (data.bias_line || []).filter(p=>p.id !== null && isFinite(p.id) && isFinite(p.vgs));
    const q = data.q_transfer;

    const transferData = pts.map(p => ({x: p.vgs, y: p.id}));
    const biasData = bias.map(p => ({x:p.vgs, y:p.id}));
    const qData = (q && isFinite(q.vgs) && isFinite(q.id)) ? [{x:q.vgs, y:q.id}] : [];

    const ds = [
      { label:'Device transfer curve', data: transferData, showLine:true, borderColor:'#0a7f72', backgroundColor:'#0a7f72', pointRadius:0, borderWidth:3, tension:0.2, spanGaps:false },
      { label:'Bias relation line', data: biasData, showLine:true, borderColor:'#d8892a', backgroundColor:'#d8892a', pointRadius:0, borderWidth:2.5, borderDash:[8,5] },
      { label:'Q-point', data: qData, showLine:false, pointRadius:7, pointHoverRadius:9, backgroundColor:'#173a5a', borderColor:'#fff', borderWidth:2 }
    ];

    const config = {
      type:'scatter',
      data:{datasets:ds},
      options:{
        responsive:true, maintainAspectRatio:false, animation:false,
        plugins:{
          qGuides:{q: qData[0] || null},
          legend:{position:'bottom', labels:{boxWidth:14, usePointStyle:true, font:{size:12}}},
          tooltip:{callbacks:{label:(c)=>`${c.dataset.label}: VGS=${fmtSmart(c.parsed.x)} V, ID=${fmtSmart(c.parsed.y)} mA`}}
        },
        scales:{
          x:{title:{display:true,text:'VGS (V)', font:{size:13, weight:'bold'}}, grid:{color:'#e6edf1'}, ticks:{maxTicksLimit:10, font:{size:12}}},
          y:{title:{display:true,text:'ID (mA)', font:{size:13, weight:'bold'}}, grid:{color:'#e6edf1'}, min:0, ticks:{font:{size:12}}, suggestedMax: Math.max(5, (data.idq_ma||0)*1.6, ...(transferData.map(p=>p.y||0))) }
        }
      }
    };
    if (transferChart) transferChart.destroy();
    transferChart = makeChart(ctx, config);
  }

  function buildLoadChart(data) {
    const ctx = el('loadChart').getContext('2d');
    const load = (data.load_line || []).filter(p=>isFinite(p.vds) && isFinite(p.id));
    const q = data.q_load;
    const qData = (q && isFinite(q.vds) && isFinite(q.id)) ? [{x:q.vds, y:q.id}] : [];
    const loadData = load.map(p=>({x:p.vds, y:p.id}));

    const ds = [
      { label:'DC drain load line', data: loadData, showLine:true, borderColor:'#3d6fa8', backgroundColor:'#3d6fa8', pointRadius:0, borderWidth:3 },
      { label:'Q-point', data: qData, showLine:false, pointRadius:7, pointHoverRadius:9, backgroundColor:'#d46a4a', borderColor:'#fff', borderWidth:2 }
    ];

    const config = {
      type:'scatter',
      data:{datasets:ds},
      options:{
        responsive:true, maintainAspectRatio:false, animation:false,
        plugins:{
          qGuides:{q: qData[0] || null},
          legend:{position:'bottom', labels:{boxWidth:14, usePointStyle:true, font:{size:12}}},
          tooltip:{callbacks:{label:(c)=>`${c.dataset.label}: VDS=${fmtSmart(c.parsed.x)} V, ID=${fmtSmart(c.parsed.y)} mA`}}
        },
        scales:{
          x:{title:{display:true,text:'VDS (V)', font:{size:13, weight:'bold'}}, grid:{color:'#e6edf1'}, min:0, ticks:{font:{size:12}}, suggestedMax: Math.max((data.vdd||0), (data.vdsq_v||0)+2, 5)},
          y:{title:{display:true,text:'ID (mA)', font:{size:13, weight:'bold'}}, grid:{color:'#e6edf1'}, min:0, ticks:{font:{size:12}}, suggestedMax: Math.max(2, (data.idq_ma||0)*1.8, ...loadData.map(p=>p.y||0)) }
        }
      }
    };
    if (loadChart) loadChart.destroy();
    loadChart = makeChart(ctx, config);
  }

  let lastResult = null;

  async function calculate() {
    const caseKey = getCase();
    const params = gatherParams();
    setMessage('กำลังคำนวณ...', 'info');
    try {
      const res = await fetch('/api/analyze', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({case: caseKey, params})
      });
      const data = await res.json();
      lastResult = data;
      setMetrics(data);
      setStatus(data.status || 'invalid');
      const kind = data.status === 'valid' ? 'good' : data.status === 'warning' ? 'warn' : data.status === 'cutoff' ? 'warn' : 'bad';
      setMessage(data.message || 'No message', kind);
      renderSchematic();
      buildTransferChart(data);
      buildLoadChart(data);
    } catch (err) {
      console.error(err);
      setStatus('invalid');
      setMessage('เกิดข้อผิดพลาดในการเชื่อมต่อ API: ' + err.message, 'bad');
    }
  }

  function bind() {
    caseSelect.addEventListener('change', () => {
      setDefaultsForCase(getCase());
      updateVisibility();
      calculate();
    });
    el('calcBtn').addEventListener('click', calculate);
    el('resetBtn').addEventListener('click', () => { setDefaultsForCase(getCase()); updateVisibility(); calculate(); });
    // live update on input change (debounced)
    let t=null;
    inputIds.forEach(id => {
      const node = el(id);
      node.addEventListener('input', () => { clearTimeout(t); t=setTimeout(calculate, 250); });
      node.addEventListener('change', () => { clearTimeout(t); calculate(); });
    });
  }

  // init
  populateCases();
  setDefaultsForCase(getCase());
  updateVisibility();
  bind();
  calculate();
})();
