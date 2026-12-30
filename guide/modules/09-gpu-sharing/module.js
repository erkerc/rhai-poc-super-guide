// MIG slice explorer (markup and styles in explorer.html)
(function(){
  var GPUS = {
    'H100 80GB':    { mem:80,  p:{ '1g':'1g.10gb', '1gL':'1g.20gb', '2g':'2g.20gb', '3g':'3g.40gb', '4g':'4g.40gb', '7g':'7g.80gb' } },
    'H100 NVL 94GB':{ mem:94,  p:{ '1g':'1g.12gb', '1gL':'1g.24gb', '2g':'2g.24gb', '3g':'3g.47gb', '4g':'4g.47gb', '7g':'7g.94gb' } },
    'H200 141GB':   { mem:141, p:{ '1g':'1g.18gb', '1gL':'1g.35gb', '2g':'2g.35gb', '3g':'3g.71gb', '4g':'4g.71gb', '7g':'7g.141gb' } },
    'B300 269GB':   { mem:269, p:{ '1g':'1g.34gb', '1gL':'1g.67gb', '2g':'2g.67gb', '3g':'3g.135gb', '4g':'4g.135gb', '7g':'7g.269gb' } }
  };
  var GEOM = { '1g':[1,1], '1gL':[1,2], '2g':[2,2], '3g':[3,4], '4g':[4,4], '7g':[7,8] }; /* [compute, memory] slices */
  var LAYOUTS = [
    { id:'balanced', name:'all-balanced', parts:['3g','2g','1g','1g'], label:function(){ return 'all-balanced'; }, strat:'mixed only' },
    { id:'1g', name:'7 × 1g', parts:['1g','1g','1g','1g','1g','1g','1g'], label:function(g){ return 'all-' + g.p['1g']; }, strat:'single or mixed' },
    { id:'1gL', name:'4 × 1g large', parts:['1gL','1gL','1gL','1gL'], label:function(g){ return 'all-' + g.p['1gL']; }, strat:'single or mixed' },
    { id:'2g', name:'3 × 2g', parts:['2g','2g','2g'], label:function(g){ return 'all-' + g.p['2g']; }, strat:'single or mixed' },
    { id:'3g', name:'2 × 3g', parts:['3g','3g'], label:function(g){ return 'all-' + g.p['3g']; }, strat:'single or mixed' },
    { id:'43', name:'4g + 3g', parts:['4g','3g'], label:function(){ return 'inference-4g-3g (custom, step 3)'; }, strat:'mixed only' },
    { id:'7g', name:'1 × 7g', parts:['7g'], label:function(g){ return 'all-' + g.p['7g']; }, strat:'single or mixed' }
  ];
  var COLORS = ['#ee0000','#5e40be','#37a3a3','#0066cc'];
  var state = { gpu:'H200 141GB', layout:'balanced' };
  var ex = document.getElementById('explorer');
  var segs = ex.querySelectorAll('.seg');

  function mkBtns(seg, items, key){
    items.forEach(function(it){
      var b = document.createElement('button'); b.type = 'button'; b.textContent = it.label; b.dataset.v = it.v;
      b.addEventListener('click', function(){ state[key] = it.v; draw(); });
      seg.appendChild(b);
    });
  }
  mkBtns(segs[0], Object.keys(GPUS).map(function(k){ return { v:k, label:k }; }), 'gpu');
  mkBtns(segs[1], LAYOUTS.map(function(l){ return { v:l.id, label:l.name }; }), 'layout');

  function cells(lane, total, idx){
    lane.innerHTML = '';
    var used = 0;
    idx.forEach(function(it){
      var d = document.createElement('div'); d.className = 'cell';
      d.style.gridColumn = 'span ' + it.n; d.style.background = it.color; d.textContent = it.text;
      d.title = it.text; lane.appendChild(d); used += it.n;
    });
    if (used < total) {
      var d = document.createElement('div'); d.className = 'cell idle';
      d.style.gridColumn = 'span ' + (total - used); d.textContent = (total - used) + ' idle';
      lane.appendChild(d);
    }
  }

  function draw(){
    [].forEach.call(segs[0].querySelectorAll('button'), function(b){ b.setAttribute('aria-pressed', b.dataset.v === state.gpu); });
    [].forEach.call(segs[1].querySelectorAll('button'), function(b){ b.setAttribute('aria-pressed', b.dataset.v === state.layout); });
    var g = GPUS[state.gpu];
    var L = LAYOUTS.filter(function(l){ return l.id === state.layout; })[0];
    var colorOf = {}, ci = 0;
    var c = [], m = [], counts = {}, usedC = 0, usedM = 0;
    L.parts.forEach(function(p){
      if (!(p in colorOf)) colorOf[p] = COLORS[ci++ % COLORS.length];
      var name = g.p[p], geo = GEOM[p];
      c.push({ n:geo[0], color:colorOf[p], text:name });
      m.push({ n:geo[1], color:colorOf[p], text:name.split('.')[1] });
      counts[name] = (counts[name] || 0) + 1; usedC += geo[0]; usedM += geo[1];
    });
    cells(document.getElementById('laneC'), 7, c);
    cells(document.getElementById('laneM'), 8, m);
    var res = Object.keys(counts).map(function(k){ return '<code>nvidia.com/mig-' + k + ': ' + (counts[k] * 8) + '</code>'; }).join('<br>');
    document.getElementById('readout').innerHTML =
      '<div><span class="k">Instances per GPU</span><span class="big">' + L.parts.length + '</span></div>' +
      '<div><span class="k">Unused per GPU</span>' + (7 - usedC) + ' of 7 compute, ' + (8 - usedM) + ' of 8 memory slices</div>' +
      '<div><span class="k">8-GPU node advertises (mixed)</span>' + res + '</div>' +
      '<div><span class="k">Node label, strategy</span><code>nvidia.com/mig.config=' + L.label(g) + '</code><br>' + L.strat + '</div>';
  }
  draw();
})();
