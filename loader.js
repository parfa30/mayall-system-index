async function loadSystems() {
  const resp = await fetch('/api/data');
  if (!resp.ok) throw new Error('HTTP ' + resp.status);
  return csvToSystems(await resp.text());
}

function csvToSystems(text) {
  const lines = text.split('\n').map(l => l.trim()).filter(Boolean);
  if (lines.length < 2) return [];

  const headers = splitRow(lines[0]).map(h => h.trim());
  const col = name => headers.indexOf(name);

  const map = {}, order = [];

  for (let i = 1; i < lines.length; i++) {
    const v = splitRow(lines[i]);
    const get = name => (v[col(name)] || '').trim();

    const sid = get('system_id');
    if (!sid) continue;

    if (!map[sid]) {
      map[sid] = { id: sid, label: get('system_label'), subsystems: [] };
      order.push(sid);
    }

    const subId   = get('subsystem_id');
    const subName = get('subsystem_name');
    if (subId && subName) {
      map[sid].subsystems.push({
        id:    subId,
        name:  subName,
        description: get('description'),
        owner: get('owner'),
      });
    }
  }

  return order.map(id => map[id]);
}

async function loadLinks() {
  const resp = await fetch('links.csv');
  if (!resp.ok) throw new Error('HTTP ' + resp.status);
  const lines = (await resp.text()).split('\n').map(l => l.trim()).filter(Boolean);
  if (lines.length < 2) return [];
  const headers = splitRow(lines[0]).map(h => h.trim());
  const col = name => headers.indexOf(name);
  return lines.slice(1).map(line => {
    const v = splitRow(line);
    const get = name => (v[col(name)] || '').trim();
    return {
      system_id:    get('system_id'),
      subsystem_id: get('subsystem_id'),
      title:        get('title'),
      url:          get('url'),
      description:  get('description'),
    };
  }).filter(d => d.system_id);
}

async function loadDrawings() {
  const resp = await fetch('/api/drawings');
  if (!resp.ok) throw new Error('HTTP ' + resp.status);
  const lines = (await resp.text()).split('\n').map(l => l.trim()).filter(Boolean);
  if (lines.length < 2) return [];
  const headers = splitRow(lines[0]).map(h => h.trim());
  const col = name => headers.indexOf(name);
  return lines.slice(1).map(line => {
    const v = splitRow(line);
    const get = name => (v[col(name)] || '').trim();
    return {
      system_id:      get('system_id'),
      subsystem_id:   get('subsystem_id'),
      drawing_number: get('drawing_number'),
      filename:       get('filename'),
      description:    get('description'),
      status:         get('status'),
      link:           get('link'),
    };
  }).filter(d => d.system_id);
}

function splitRow(row) {
  const fields = [];
  let field = '', inQ = false;
  for (let i = 0; i < row.length; i++) {
    const c = row[i];
    if (c === '"') {
      if (inQ && row[i + 1] === '"') { field += '"'; i++; }
      else { inQ = !inQ; }
    } else if (c === ',' && !inQ) {
      fields.push(field); field = '';
    } else {
      field += c;
    }
  }
  fields.push(field);
  return fields;
}
