const $ = (selector) => document.querySelector(selector);
const fieldNames = {wheat:'小麦', corn:'玉米', rice:'水稻', vegetable:'蔬菜'};
let zoom = 100;
let selectedField = null;
let refreshBusy = false;

async function api(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || '请求失败');
  return body;
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
}
function toast(text) {
  const el = $('#toast'); el.textContent = text; el.classList.add('show');
  clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove('show'), 2200);
}
function selectField(id) {
  selectedField = id;
  document.querySelectorAll('.parcel').forEach(parcel => parcel.classList.toggle('selected', parcel.dataset.field === id));
}
function updateModel(fields, execution) {
  fields.forEach(field => {
    const group = document.querySelector(`.parcel[data-field="${field.id}"]`);
    const face = document.getElementById(`parcel-${field.id}`);
    const label = document.getElementById(`label-${field.id}`);
    if (!group || !face || !label) return;
    group.classList.toggle('dry', Number(field.soil_mo) < 58);
    group.classList.toggle('wet', Number(field.soil_mo) > 82);
    group.classList.toggle('active', execution.active_field === field.id);
    label.textContent = `湿度 ${Math.round(field.soil_mo)}% · 水位 ${Math.round(field.water_level)}%`;
    group.setAttribute('aria-label', `${field.name}，${fieldNames[field.crop] || field.crop}，土壤湿度${Math.round(field.soil_mo)}%`);
  });
  if (selectedField) selectField(selectedField);
}
function renderSchedule(schedule) {
  $('#planCount').textContent = String(schedule.filter(item => item.need_liters > 0).length).padStart(2, '0');
  $('#schedule').innerHTML = schedule.map((field, index) => {
    const status = field.urgency > 0 ? '优先处理' : (field.need_liters > 0 ? '关注' : '适宜');
    const action = field.need_liters > 0
      ? `<button data-field="${escapeHtml(field.id)}" class="irrigate">运行模拟方案 <span>→</span></button>`
      : '<span class="not-needed">当前无需灌溉</span>';
    return `<article class="schedule-item"><div class="schedule-meta"><strong>${escapeHtml(field.name)} · ${fieldNames[field.crop] || escapeHtml(field.crop)}</strong><span class="priority-chip">${status}</span></div><div class="schedule-detail"><span>建议水量</span><b>${Number(field.need_liters).toFixed(1)} L</b></div>${action}</article>`;
  }).join('') || '<p class="empty">暂无田块数据</p>';
  document.querySelectorAll('.irrigate').forEach(button => button.addEventListener('click', () => execute(button.dataset.field)));
}
function renderAlerts(state) {
  const items = Object.entries(state.alerts).flatMap(([id, alerts]) => alerts.map(alert => {
    const field = state.fields.find(item => item.id === id);
    return `<div class="alert ${alert.level === 'danger' ? 'danger' : ''}">${escapeHtml(field?.name || id)}：${escapeHtml(alert.text)}</div>`;
  }));
  $('#alertCount').textContent = String(items.length).padStart(2, '0');
  $('#alerts').innerHTML = items.length ? items.join('') : '<p class="empty">各监测点状态正常</p>';
}
function renderWaterBalance(state) {
  $('#balanceCards').innerHTML = state.fields.map(field => {
    const item = state.water_balance[field.id];
    return `<article class="balance-card"><strong>${escapeHtml(field.name)} · ${escapeHtml(item.stage_name)}</strong><span>ET₀ ${item.et0_mm} mm × Kc ${item.kc} = ETc ${item.etc_mm} mm</span><span>有效雨量 ${item.effective_rain_mm} mm · 面积 ${item.area_m2} m²</span><b class="balance-number">${item.recommended_liters}<small>L / 日估算</small></b><small>${escapeHtml(item.model_note)}</small></article>`;
  }).join('');
}
function renderHistory(history) {
  $('#history').innerHTML = history.length
    ? `<div class="history-table">${history.map(row => `<div><span>${escapeHtml(row.timestamp)}</span><b>${escapeHtml(row.field_name)}</b><span>${Number(row.liters).toFixed(1)} L</span><span>${row.soil_before}% → ${row.soil_after}%</span></div>`).join('')}</div>`
    : '<p class="empty">尚无灌溉记录，执行模拟方案后会显示在这里。</p>';
}
function renderFieldStatus(fields) {
  $('#fieldStatus').innerHTML = fields.map(field => {
    const moisture = Math.max(0, Math.min(100, Number(field.soil_mo)));
    const cls = moisture < 58 ? 'dry' : moisture > 82 ? 'wet' : '';
    return `<div class="field-status ${cls}"><strong>${escapeHtml(field.name)}</strong><span>${Math.round(moisture)}%</span><div class="moisture-track"><i style="width:${moisture}%"></i></div></div>`;
  }).join('');
}
async function refresh() {
  if (refreshBusy) return;
  refreshBusy = true;
  try {
    const state = await api('/api/state');
    updateModel(state.fields, state.execution);
    renderSchedule(state.schedule);
    renderAlerts(state);
    renderWaterBalance(state);
    renderHistory(state.history);
    renderFieldStatus(state.fields);
    $('#smartWater').innerHTML = `${Number(state.execution.smart_liters).toFixed(1)} <small>L</small>`;
    $('#traditionalWater').textContent = `${Number(state.execution.traditional_liters).toFixed(1)} L`;
    $('#savingRate').textContent = `${Number(state.savings.saving_rate).toFixed(1)}%`;
  } catch (error) { toast(error.message); }
  finally { refreshBusy = false; }
}
async function execute(id) {
  try {
    const result = await api(`/api/execute/${encodeURIComponent(id)}`, {method:'POST'});
    toast(result.liters ? `已模拟灌溉 ${Number(result.liters).toFixed(1)} L` : result.message);
    await refresh();
  } catch (error) { toast(error.message); }
}
[['temperature','temperatureValue','℃'],['humidity','humidityValue','%'],['rain','rainValue',' mm'],['forecastRain','forecastValue',' mm']].forEach(([id,label,suffix]) => {
  $(`#${id}`).addEventListener('input', event => { $(`#${label}`).textContent = event.target.value + suffix; });
});
$('#updateWeather').addEventListener('click', async () => {
  try {
    await api('/api/weather', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({temperature:$('#temperature').value, humidity:$('#humidity').value, rain:$('#rain').value, forecast_rain:$('#forecastRain').value})});
    toast('气象与降雨预报已更新'); await refresh();
  } catch (error) { toast(error.message); }
});
$('#simulate').addEventListener('click', async () => {
  try { await api('/api/simulate', {method:'POST'}); toast('田间传感器数据已模拟更新'); await refresh(); }
  catch (error) { toast(error.message); }
});
$('#reset').addEventListener('click', async () => {
  try {
    await api('/api/reset', {method:'POST'});
    [['temperature','27','27℃'],['humidity','48','48%'],['rain','0','0 mm'],['forecastRain','0','0 mm']].forEach(([id,value,label]) => { $(`#${id}`).value=value; $(`#${id}Value`).textContent=label; });
    selectedField = null; toast('已恢复初始演示数据'); await refresh();
  } catch (error) { toast(error.message); }
});
document.querySelectorAll('.parcel').forEach(parcel => {
  parcel.addEventListener('click', () => selectField(parcel.dataset.field));
  parcel.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); selectField(parcel.dataset.field); } });
});
function setZoom(next) {
  zoom = Math.max(80, Math.min(130, next));
  $('#irrigationModel').style.transform = `scale(${zoom / 100})`;
  $('#zoomLabel').textContent = `${zoom}%`;
}
$('#zoomIn').addEventListener('click', () => setZoom(zoom + 10));
$('#zoomOut').addEventListener('click', () => setZoom(zoom - 10));
$('#fitModel').addEventListener('click', () => setZoom(100));
refresh(); setInterval(refresh, 5000);
