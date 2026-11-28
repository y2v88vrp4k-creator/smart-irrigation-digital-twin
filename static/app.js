const $ = (selector) => document.querySelector(selector);
const fieldsEl = $('#fields');

function cropName(crop) { return {wheat:'小麦', corn:'玉米', rice:'水稻', vegetable:'蔬菜'}[crop] || crop; }

async function api(url, options) {
  const response = await fetch(url, options);
  return response.json();
}

async function refresh() {
  const state = await api('/api/state');
  fieldsEl.innerHTML = state.fields.map(field => {
    const cls = field.soil_mo < 58 ? 'dry' : field.soil_mo > 82 ? 'wet' : '';
    const active = state.execution.active_field === field.id ? 'active' : '';
    return `<article class="field-card ${cls} ${active}">
      <strong>${field.name}·${cropName(field.crop)}</strong>
      <span>土壤湿度 ${Math.round(field.soil_mo)}%</span>
      <span>水位 ${Math.round(field.water_level)}%</span>
    </article>`;
  }).join('');

  $('#schedule').innerHTML = state.schedule.map(field => {
    const action = field.need_liters > 0
      ? `<button onclick="execute('${field.id}')">执行灌溉 · ${field.need_liters}L</button>`
      : '<span>无需灌溉</span>';
    return `<div class="schedule-item"><strong>${field.name}</strong><span>${field.status}｜建议 ${field.need_liters}L</span>${action}</div>`;
  }).join('');

  const alertItems = Object.entries(state.alerts).flatMap(([id, items]) =>
    items.map(alert => `<div class="alert ${alert.level}">${state.fields.find(f => f.id === id).name}：${alert.text}</div>`));
  $('#alerts').innerHTML = alertItems.length ? alertItems.join('') : '<p class="empty">暂无异常</p>';

  $('#smartWater').textContent = `${state.execution.smart_liters.toFixed(1)} L`;
  $('#traditionalWater').textContent = `${state.savings.saved_liters ? (state.execution.traditional_liters).toFixed(1) : 50} L`;
  $('#savingRate').textContent = `${state.savings.saving_rate || 0}%`;
}

async function execute(id) {
  const result = await api(`/api/execute/${id}`, {method:'POST'});
  toast(`已为田块执行灌溉 ${result.liters} 升`);
  await refresh();
}

function toast(text) {
  const element = $('#toast');
  element.textContent = text;
  element.classList.add('show');
  setTimeout(() => element.classList.remove('show'), 1800);
}

['temperature','humidity','rain'].forEach(id => {
  $(`#${id}`).addEventListener('input', event => {
    const suffix = id === 'temperature' ? '℃' : id === 'humidity' ? '%' : ' mm';
    $(`#${id}Value`).textContent = event.target.value + suffix;
  });
});

$('#updateWeather').addEventListener('click', async () => {
  await api('/api/weather', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({
    temperature: $('#temperature').value,
    humidity: $('#humidity').value,
    rain: $('#rain').value
  })});
  toast('气象参数已更新');
  refresh();
});

$('#simulate').addEventListener('click', async () => { await api('/api/simulate', {method:'POST'}); toast('田间数据已更新'); refresh(); });
$('#reset').addEventListener('click', async () => { await api('/api/reset', {method:'POST'}); toast('实验数据已重置'); refresh(); });

refresh();
setInterval(refresh, 5000);
