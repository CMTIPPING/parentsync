
async function loadPayload(){
  const res = await fetch('../data/today.json?cache=' + Date.now());
  const payload = await res.json();
  document.getElementById('date').textContent = new Date(payload.today).toDateString();
  document.getElementById('pickup').textContent = payload.availability.who_off || '—';
  document.getElementById('dinner').textContent = payload.dinner.recipe_id || '—';
  document.getElementById('prep').textContent = payload.availability.meal_prep_day ? 'Yes' : 'No';
  document.getElementById('lowstock').textContent = payload.alerts.low_stock_count || 0;

  document.getElementById('swap').textContent = payload.swap.suggestion || 'No swap suggested.';

  const prepList = document.getElementById('prep-list');
  prepList.innerHTML = '';
  (payload.prep_tasks || []).forEach(row => {
    const li = document.createElement('li');
    li.textContent = `${row.for_dinner_date}: ${row.recipe_id} — ${row.suggested_prep}`;
    prepList.appendChild(li);
  });

  const stores = document.getElementById('stores');
  stores.innerHTML = '';
  (payload.shopping_by_store || []).forEach(s => {
    const li = document.createElement('li');
    li.textContent = `${s.store}: $${(s.total_cost || 0).toFixed(2)}`;
    stores.appendChild(li);
  });

  const dl = document.getElementById('deadlines');
  dl.innerHTML = '';
  // pull expanded list for visibility
  const dres = await fetch('../data/expanded_reminders.csv?cache=' + Date.now());
  if(dres.ok){
    const text = await dres.text();
    const lines = text.trim().split('\n').slice(1).slice(0,5);
    lines.forEach(line => {
      const cols = line.split(',');
      const title = cols[0]; const when = cols[2] || cols[1];
      const li = document.createElement('li');
      li.textContent = `${when}: ${title}`;
      dl.appendChild(li);
    });
  }
}

async function regenerate(){
  // This button is a hint for static hosting: instruct the user to run build.py.
  alert('To regenerate Today & ICS, run scripts/build.py on your server or local machine. This keeps the dashboard static and Echo Show-friendly.');
}

document.getElementById('regen').addEventListener('click', regenerate);
loadPayload();

  // Allergies tile
  const allergyEl = document.getElementById('allergies');
  if (allergyEl){
    try {
      const confRes = await fetch('../data/recipe_conflicts.csv?cache=' + Date.now());
      if (confRes.ok){
        const txt = await confRes.text();
        const lines = txt.trim().split('\n').slice(1).slice(0,5);
        if(lines.length){
          const ul = document.createElement('ul');
          lines.forEach(line => {
            const cols = line.split(',');
            const li = document.createElement('li');
            li.textContent = `${cols[0]} → ${cols[1]} (${cols[2]}) ${cols[3] ? '- ' + cols[3] : ''}`;
            ul.appendChild(li);
          });
          allergyEl.appendChild(ul);
        } else {
          allergyEl.textContent = 'No conflicts.';
        }
      }
    } catch(e){
      allergyEl.textContent = 'No conflicts.';
    }
  }

  // Guest Mode tile
  const guestEl = document.getElementById('guest');
  if(guestEl){
    try {
      const availRes = await fetch('../data/availability.csv?cache=' + Date.now());
      if(availRes.ok){
        const txt = await availRes.text();
        const lines = txt.trim().split('\n');
        const headers = lines[0].split(',');
        const guestIdx = headers.indexOf('guest_allergens');
        const dateIdx = headers.indexOf('date');
        const today = new Date().toISOString().split('T')[0];
        for(let i=1;i<lines.length;i++){
          const cols = lines[i].split(',');
          if(cols[dateIdx] === today){
            const guestStr = cols[guestIdx];
            if(guestStr && guestStr.trim()){
              guestEl.textContent = "Guest allergens: " + guestStr;
            } else {
              guestEl.textContent = "No guest allergens today.";
            }
            break;
          }
        }
      }
    } catch(e){
      guestEl.textContent = 'Guest info unavailable.';
    }
  }

  // Forms due tile
  try {
    const fres = await fetch('../data/forms_todos.csv?cache=' + Date.now());
    if(fres.ok){
      const text = await fres.text();
      const lines = text.trim().split('\n');
      if(lines.length > 1){
        const hdr = lines[0].split(',');
        const rows = lines.slice(1).map(l => {
          const cols = l.split(',');
          const obj = {}; hdr.forEach((h,i)=> obj[h]=cols[i]);
          return obj;
        });
        // sort by due_date ascending
        rows.sort((a,b)=> (a.due_date||'').localeCompare(b.due_date||''));
        const due = rows.filter(r => (r.status||'pending') !== 'completed').slice(0,5);
        if(due.length){
          const el = document.getElementById('forms_due');
          el.innerHTML = '<ul>' + due.map(r => `<li>${r.title} — due ${r.due_date}</li>`).join('') + '</ul>';
        }
      }
    }
  } catch(e){ /* ignore */ }


  async function completeForm(id){
    try{
      const r = await fetch('/api/forms/complete', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({id})
      });
      if(r.ok){
        // Refresh the tile by reloading the page section
        location.reload();
      }
    } catch(e){ /* ignore */ }
  }

  // Re-render forms with action buttons
  try {
    const fres2 = await fetch('../data/forms_todos.csv?cache=' + Date.now());
    if(fres2.ok){
      const text2 = await fres2.text();
      const lines2 = text2.trim().split('\n');
      if(lines2.length > 1){
        const hdr2 = lines2[0].split(',');
        const rows2 = lines2.slice(1).map(l => {
          const cols = l.split(',');
          const obj = {}; hdr2.forEach((h,i)=> obj[h]=cols[i]);
          return obj;
        });
        rows2.sort((a,b)=> (a.due_date||'').localeCompare(b.due_date||''));
        const due2 = rows2.filter(r => (r.status||'pending') !== 'completed').slice(0,5);
        if(due2.length){
          const el2 = document.getElementById('forms_due');
          el2.innerHTML = '<ul>' + due2.map(r => {
            const tid = r.template_id || '';
            const cidx = parseInt(r.child_index || '0', 10);
            const btns = `<button style="margin-left:8px" onclick="fillForm('${tid}', ${cidx}, 'parent1')">Fill & Download</button>` +
                         `<button style="margin-left:8px" onclick="completeForm('${r.id || (r.title||'').toLowerCase().replace(/[^a-z0-9]+/g,'_')}')">Mark Completed</button>`;
            return `<li data-id="${r.id||''}">${r.title} — due ${r.due_date} ${btns}</li>`;
          }).join('') + '</ul>';
        }
      }
    }
  } catch(e){ /* ignore */ }
