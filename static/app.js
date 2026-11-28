const $ = (selector) => document.querySelector(selector);
const fieldsEl = $('#fields');
function cropName(crop) { return {wheat:'小麦', corn:'玉米', rice:'水稻', vegetable:'蔬菜'}[crop] || crop; }
async function api(url, options) {
  const response = await fetch(url, options); const body = await response.json();
  if (!response.ok) throw new Error(body.error || '请求失败'); return body;
}
function toast(text) { const el = $('#toast'); el.textContent = text; el.classList.add('show'); setTimeout(() => el.classList.remove('show'), 2200); }

async function refresh() {
  try {
    const state = await api('/api/state');
    fieldsEl.innerHTML = state.fields.map(field => {
      const cls = field.soil_mo < 58 ? 'dry' : field.soil_mo > 82 ? 'wet' : '';
      const active = state.execution.active_field === field.id ? 'active' : '';
      return `<article class="field-card ${cls} ${active}"><strong>${field.name}·${cropName(field.crop)}</strong><span>土壤湿度 ${Math.round(field.soil_mo)}%</span><span>水位 ${Math.round(field.water_level)}%</span></article>`;
    }).join('');
    $('#schedule').innerHTML = state.schedule.map(field => {
      const action = field.need_liters > 0 ? `<button data-field="${field.id}" class="irrigate">执行模拟灌溉 · ${field.need_liters} L</button>` : '<span>无需灌溉</span>';
      return `<div class="schedule-item"><strong>${field.name}</strong><span>${field.status}｜建议 ${field.need_liters} L</span>${action}</div>`;
    }).join('');
    const alertItems = Object.entries(state.alerts).flatMap(([id, items]) => items.map(alert => `<div class="alert ${alert.level}">${state.fields.find(f => f.id === id).name}：${alert.text}</div>`));
    $('#alerts').innerHTML = alertItems.length ? alertItems.join('') : '<p class="empty">暂无异常</p>';
    $('#smartWater').textContent = `${state.execution.smart_liters.toFixed(1)} L`;
    $('#traditionalWater').textContent = `${state.execution.traditional_liters.toFixed(1)} L`;
    $('#savingRate').textContent = `${state.savings.saving_rate}%`;
    $('#balanceCards').innerHTML = state.fields.map(field => {
      const b = state.water_balance[field.id];
      return `<article class="balance-card"><strong>${field.name} · ${b.stage_name}</strong><span>ET₀ ${b.et0_mm} mm × Kc ${b.kc} = ETc ${b.etc_mm} mm</span><span>有效雨量 ${b.effective_rain_mm} mm｜估算需水 ${b.recommended_liters} L</span><small>${b.model_note}</small></article>`;
    }).join('');
    $('#history').innerHTML = state.history.length ? `<div class="history-table">${state.history.map(row => `<div><span>${row.timestamp}</span><b>${row.field_name}</b><span>${row.liters} L</span><span>${row.soil_before}% → ${row.soil_after}%</span></div>`).join('')}</div>` : '<p class="empty">尚无灌溉记录</p>';
    document.querySelectorAll('.irrigate').forEach(button => button.addEventListener('click', () => execute(button.dataset.field)));
  } catch (error) { toast(error.message); }
}
async function execute(id) {
  try { const result = await api(`/api/execute/${id}`, {method:'POST'}); toast(result.liters ? `已模拟灌溉 ${result.liters} L` : result.message); await refresh(); }
  catch (error) { toast(error.message); }
}
[['temperature','temperatureValue','℃'],['humidity','humidityValue','%'],['rain','rainValue',' mm'],['forecastRain','forecastValue',' mm']].forEach(([id,label,suffix]) => {
  $(`#${id}`).addEventListener('input', event => { $(`#${label}`).textContent = event.target.value + suffix; });
});
$('#updateWeather').addEventListener('click', async () => {
  try {
    await api('/api/weather', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({temperature:$('#temperature').value, humidity:$('#humidity').value, rain:$('#rain').value, forecast_rain:$('#forecastRain').value})});
    toast('气象与降雨预报已更新'); refresh();
  } catch (error) { toast(error.message); }
});
$('#simulate').addEventListener('click', async () => { await api('/api/simulate', {method:'POST'}); toast('田间数据已更新'); refresh(); });
$('#reset').addEventListener('click', async () => {
  await api('/api/reset', {method:'POST'});
  [['temperature','27','27℃'],['humidity','48','48%'],['rain','0','0 mm'],['forecastRain','0','0 mm']].forEach(([id,value,label]) => { $(`#${id}`).value=value; $(`#${id}Value`).textContent=label; });
  toast('实验数据已重置'); refresh();
});
refresh(); setInterval(refresh, 5000);
