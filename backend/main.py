import os
import sqlite3
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="BCC Auto Ecosystem Full API (3D + Partners + Escrow)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

DB_PATH = os.path.join(BASE_DIR, "bcc_auto.db")

CHECKPOINTS = [
    {"stage": 1, "name": "1. США / Корея", "comment": "Выкуп на аукционе (CarFax проверен), фотоотчёт на терминале", "tranche_pct": 30},
    {"stage": 2, "name": "2. Грузия (Поти/Батуми)", "comment": "Морской фрахт завершён, выгрузка в терминале Поти", "tranche_pct": 25},
    {"stage": 3, "name": "3. Чёрное море / Транзит", "comment": "Паромная и транзитная переправа, контроль коносамента", "tranche_pct": 20},
    {"stage": 4, "name": "4. Каспий / Казахстан", "comment": "Прибытие через Актау в Алматы, растаможка (буфер 3%) и СБКТС", "tranche_pct": 15},
    {"stage": 5, "name": "5. Приехало — забирайте", "comment": "Акт приёмки подписан, залог оформлен в БЦК, выплачено 100%", "tranche_pct": 10},
]


@app.get("/3d-viewer", response_class=HTMLResponse, tags=["3D & Parts"])
def view_3d_car():
    return r"""
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>BCC Auto 3D</title>
  <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.5.0/model-viewer.min.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
    body {
      background: #f4f6f8;
      color: #101828;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      height: 100vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .viewer-zone {
      position: relative;
      height: 44vh;
      min-height: 240px;
      background: radial-gradient(circle at 50% 48%, #1e293b 0%, #090d16 100%);
      display: flex;
      flex-direction: column;
    }
    .hint {
      position: absolute;
      top: 10px;
      left: 12px;
      z-index: 5;
      font-size: 11px;
      color: #cbd5e1;
      background: rgba(15, 23, 42, 0.72);
      padding: 5px 10px;
      border-radius: 999px;
      pointer-events: none;
    }
    model-viewer {
      width: 100%;
      flex: 1;
      --poster-color: transparent;
    }
    .zone-bar {
      display: flex;
      gap: 6px;
      padding: 8px 12px 14px;
      overflow-x: auto;
      z-index: 20;
      position: relative;
    }
    .zone-btn {
      border: 1px solid rgba(255, 255, 255, 0.2);
      background: rgba(15, 23, 42, 0.75);
      color: #e2e8f0;
      padding: 7px 13px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
    }
    .zone-btn.active {
      background: #2563eb;
      border-color: #3b82f6;
      color: #ffffff;
    }
    .sheet {
      flex: 1;
      background: #f4f6f8;
      border-radius: 20px 20px 0 0;
      margin-top: -10px;
      z-index: 20;
      position: relative;
      padding: 12px 14px 24px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .tabs {
      display: flex;
      background: #ffffff;
      border-radius: 12px;
      padding: 4px;
    }
    .tab {
      flex: 1;
      text-align: center;
      padding: 8px 0;
      font-size: 13px;
      font-weight: 600;
      color: #475467;
      border-radius: 9px;
      cursor: pointer;
    }
    .tab.active {
      background: #101828;
      color: #ffffff;
    }
    .card {
      background: #ffffff;
      border-radius: 16px;
      padding: 14px;
      box-shadow: 0 1px 3px rgba(16, 24, 40, 0.05);
    }
    .card-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
    }
    .card-title {
      font-size: 15px;
      font-weight: 700;
    }
    .badge {
      font-size: 11px;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 999px;
      background: #f1f5f9;
      color: #334155;
    }
    .table {
      border: 1px solid #e4e7ec;
      border-radius: 12px;
      overflow: hidden;
      margin-bottom: 12px;
    }
    .row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 9px 12px;
      border-bottom: 1px solid #eaecf0;
      font-size: 13px;
    }
    .row:last-child { border-bottom: none; }
    .row.head {
      background: #f9fafb;
      font-size: 11px;
      font-weight: 700;
      color: #475467;
    }
    .row.foot {
      background: #f2f4f7;
      font-weight: 700;
    }
    .sku {
      display: block;
      font-size: 11px;
      color: #667085;
      margin-top: 2px;
    }
    .price {
      font-weight: 700;
      white-space: nowrap;
      margin-left: 8px;
    }
    .total-val {
      font-size: 15px;
      color: #2563eb;
    }
    .check-item {
      display: flex;
      align-items: center;
      padding: 10px 0;
      border-bottom: 1px solid #eaecf0;
      cursor: pointer;
    }
    .check-item:last-of-type { border-bottom: none; }
    .box {
      width: 20px;
      height: 20px;
      border-radius: 6px;
      border: 1.5px solid #d0d5dd;
      margin-right: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 12px;
      color: #fff;
      flex-shrink: 0;
    }
    .box.checked {
      background: #2563eb;
      border-color: #2563eb;
    }
    .cta {
      width: 100%;
      padding: 12px;
      border: none;
      border-radius: 12px;
      background: #2563eb;
      color: #ffffff;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
    }
    .cta:active {
      opacity: 0.85;
    }
    .toast {
      background: #ecfdf3;
      border: 1px solid #abefc6;
      color: #067647;
      padding: 10px 12px;
      border-radius: 12px;
      font-size: 12px;
      font-weight: 600;
    }
  </style>
</head>
<body>
  <div class="viewer-zone">
    <div class="hint">Крутите 3D-модель · Выберите узел</div>
    <model-viewer
      id="mv"
      src="/static/car.glb"
      camera-controls
      bounds="tight"
      shadow-intensity="1.2"
      shadow-softness="0.8"
      exposure="0.95"
      environment-image="neutral"
      camera-orbit="38deg 74deg 108%"
    ></model-viewer>
    <div class="zone-bar">
      <button type="button" class="zone-btn active" data-zone="wheel" onclick="selectZone('wheel')">Колёса</button>
      <button type="button" class="zone-btn" data-zone="engine" onclick="selectZone('engine')">Капот / ДВС</button>
      <button type="button" class="zone-btn" data-zone="body" onclick="selectZone('body')">Кузов</button>
      <button type="button" class="zone-btn" data-zone="cabin" onclick="selectZone('cabin')">Стёкла / Салон</button>
    </div>
  </div>

  <div class="sheet">
    <div class="tabs">
      <div class="tab active" data-tab="3d" onclick="switchTab('3d')">3D-модель</div>
      <div class="tab" data-tab="to" onclick="switchTab('to')">Тех (ТО)</div>
      <div class="tab" data-tab="parts" onclick="switchTab('parts')">Запчасти</div>
    </div>

    <div id="tab-3d" class="card">
      <div class="card-head">
        <span id="node-title" class="card-title">Колёса и ходовая часть</span>
        <span id="node-count" class="badge">3 поз.</span>
      </div>
      <div class="table" id="node-table"></div>
      <button type="button" id="node-cta" class="cta" onclick="orderCurrentNode()">Оформить по узлу колёс</button>
    </div>

    <div id="tab-to" class="card" style="display:none;">
      <div class="card-head">
        <span class="card-title">Регламентное ТО (скидка BCC 10%)</span>
      </div>
      <div id="to-list"></div>
      <div class="row foot" style="margin: 8px 0 12px; border-radius: 10px;">
        <span>Итого со скидкой 10%:</span>
        <span id="to-total" class="total-val">46 530 ₸</span>
      </div>
      <button type="button" class="cta" onclick="confirmTo()">Подтвердить запись на ТО</button>
    </div>

    <div id="tab-parts" class="card" style="display:none;">
      <div class="card-head">
        <span class="card-title">Каталог запчастей</span>
      </div>
      <div id="parts-list"></div>
      <div class="row foot" style="margin: 8px 0 12px; border-radius: 10px;">
        <span>Выбрано на сумму:</span>
        <span id="parts-total" class="total-val">45 500 ₸</span>
      </div>
      <button type="button" class="cta" onclick="orderParts()">Заказать в рассрочку BCC 0-0-12</button>
    </div>

    <div id="toast" class="toast" style="display:none;"></div>
  </div>

  <script>
    const PARTS_MAP = {
      wheel: {
        partId: 3,
        title: 'Колёса и ходовая часть',
        cta: 'Оформить по узлу колёс',
        total: 78000,
        totalText: '78 000 ₸',
        items: [
          { name: 'Колодки тормозные передние', sku: '04465-33471', priceText: '34 000 ₸' },
          { name: 'Тормозной диск (пара)', sku: 'BRK-DSC-02', priceText: '28 000 ₸' },
          { name: 'Шина / балансировочный комплект', sku: 'WHL-SET-04', priceText: '16 000 ₸' },
        ],
      },
      engine: {
        partId: 4,
        title: 'Капотный отсек и ДВС',
        cta: 'Оформить по узлу ДВС',
        total: 44700,
        totalText: '44 700 ₸',
        items: [
          { name: 'Масло моторное 5W-30', sku: '08880-83714', priceText: '24 500 ₸' },
          { name: 'Фильтр масляный', sku: '90915-YZZD4', priceText: '6 200 ₸' },
          { name: 'Ремень приводной / ролики', sku: 'ENG-BLT-04', priceText: '14 000 ₸' },
        ],
      },
      body: {
        partId: 1,
        title: 'Кузовные элементы',
        cta: 'Оформить по узлу кузова',
        total: 303000,
        totalText: '303 000 ₸',
        items: [
          { name: 'Передний бампер', sku: 'BDY-BMP-F', priceText: '165 000 ₸' },
          { name: 'Задний бампер', sku: 'BDY-BMP-R', priceText: '122 000 ₸' },
          { name: 'Набор полировальных паст и воска', sku: 'BDY-POL-01', priceText: '16 000 ₸' },
        ],
      },
      cabin: {
        partId: 2,
        title: 'Остекление и салон',
        cta: 'Оформить по узлу остекления',
        total: 18200,
        totalText: '18 200 ₸',
        items: [
          { name: 'Щётки стеклоочистителя комплект', sku: '85212-33210', priceText: '12 200 ₸' },
          { name: 'Фильтр салонный', sku: 'FLT-CBN-01', priceText: '6 000 ₸' },
        ],
      },
    };

    const toItems = [
      { partId: 4, name: 'Масло моторное 5W-30 + фильтр', note: 'Позиция ТО', price: 28500, checked: true },
      { partId: 4, name: 'Фильтр салонный', note: 'Позиция ТО', price: 9200, checked: true },
      { partId: 3, name: 'Комплект расходников ходовой', note: 'Позиция ТО', price: 14000, checked: true },
    ];

    const catalogItems = [
      { partId: 5, name: 'Колодки тормозные передние', sku: '58101-D7A00', price: 34000, checked: true },
      { partId: 4, name: 'Фильтр воздушный двигателя', sku: '28113-D3300', price: 11500, checked: true },
      { partId: 4, name: 'Свечи зажигания (комплект 4 шт.)', sku: '18846-11070', price: 26800, checked: false },
    ];

    const urlParams = new URLSearchParams(window.location.search);
    const activeCarId = Number(urlParams.get('carId')) || 1;
    let currentZone = 'wheel';
    const mv = document.getElementById('mv');
    const baseMaterials = new Map();

    function fmt(n) {
      return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    }

    function showToast(text, isError) {
      const el = document.getElementById('toast');
      el.textContent = text;
      el.style.background = isError ? '#fef3f2' : '#ecfdf3';
      el.style.borderColor = isError ? '#fecdca' : '#abefc6';
      el.style.color = isError ? '#b42318' : '#067647';
      el.style.display = 'block';
    }

    function detectZoneByName(name) {
      const n = (name || '').toLowerCase();
      if (n.includes('wheel') || n.includes('tire') || n.includes('rim') || n.includes('brake') || n.includes('disc')) return 'wheel';
      if (n.includes('hood') || n.includes('bonnet') || n.includes('engine') || n.includes('grille') || n.includes('light')) return 'engine';
      if (n.includes('glass') || n.includes('window') || n.includes('windshield') || n.includes('interior') || n.includes('seat')) return 'cabin';
      return 'body';
    }

    function highlightZone(zone) {
      if (!mv || !mv.model || !mv.model.materials) return;
      mv.model.materials.forEach((mat, idx) => {
        const pbr = mat.pbrMetallicRoughness;
        if (!pbr) return;
        if (!baseMaterials.has(idx)) {
          const c = [...pbr.baseColorFactor];
          const isFlatWhite = c[0] > 0.92 && c[1] > 0.92 && c[2] > 0.92 && !pbr.baseColorTexture;
          baseMaterials.set(idx, isFlatWhite ? [0.42, 0.46, 0.52, 1] : c);
        }
        const matZone = detectZoneByName(mat.name);
        if (matZone === zone) {
          pbr.setBaseColorFactor([0.22, 0.52, 0.98, 1]);
          if (mat.setEmissiveFactor) mat.setEmissiveFactor([0.05, 0.12, 0.25]);
        } else {
          pbr.setBaseColorFactor(baseMaterials.get(idx));
          if (mat.setEmissiveFactor) mat.setEmissiveFactor([0, 0, 0]);
        }
      });
    }

    function renderNode(zone) {
      const data = PARTS_MAP[zone];
      if (!data) return;
      document.getElementById('node-title').textContent = data.title;
      document.getElementById('node-count').textContent = data.items.length + ' поз.';
      document.getElementById('node-cta').textContent = data.cta;

      let html = '<div class="row head"><span>Деталь / Артикул</span><span>Стоимость</span></div>';
      data.items.forEach(item => {
        html += `<div class="row"><div><strong>${item.name}</strong><span class="sku">${item.sku}</span></div><span class="price">${item.priceText}</span></div>`;
      });
      html += `<div class="row foot"><span>Сумма по списку:</span><span class="total-val">${data.totalText}</span></div>`;
      document.getElementById('node-table').innerHTML = html;
    }

    function selectZone(zone) {
      currentZone = zone;
      document.querySelectorAll('.zone-btn').forEach(b => b.classList.toggle('active', b.dataset.zone === zone));
      highlightZone(zone);
      renderNode(zone);
    }

    function switchTab(tab) {
      document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === tab));
      document.getElementById('tab-3d').style.display = tab === '3d' ? 'block' : 'none';
      document.getElementById('tab-to').style.display = tab === 'to' ? 'block' : 'none';
      document.getElementById('tab-parts').style.display = tab === 'parts' ? 'block' : 'none';
      document.getElementById('toast').style.display = 'none';
    }

    function renderChecklists() {
      let toHtml = '';
      let toSum = 0;
      toItems.forEach((it, idx) => {
        if (it.checked) toSum += it.price;
        toHtml += `<div class="check-item" onclick="toggleTo(${idx})"><div class="box ${it.checked ? 'checked' : ''}">${it.checked ? '✓' : ''}</div><div style="flex:1"><strong>${it.name}</strong><span class="sku">${it.note}</span></div><span class="price">${fmt(it.price)} ₸</span></div>`;
      });
      document.getElementById('to-list').innerHTML = toHtml;
      document.getElementById('to-total').textContent = fmt(Math.round(toSum * 0.9)) + ' ₸';

      let pHtml = '';
      let pSum = 0;
      catalogItems.forEach((it, idx) => {
        if (it.checked) pSum += it.price;
        pHtml += `<div class="check-item" onclick="togglePart(${idx})"><div class="box ${it.checked ? 'checked' : ''}">${it.checked ? '✓' : ''}</div><div style="flex:1"><strong>${it.name}</strong><span class="sku">${it.sku}</span></div><span class="price">${fmt(it.price)} ₸</span></div>`;
      });
      document.getElementById('parts-list').innerHTML = pHtml;
      document.getElementById('parts-total').textContent = fmt(pSum) + ' ₸';
    }

    function toggleTo(idx) {
      toItems[idx].checked = !toItems[idx].checked;
      renderChecklists();
    }

    function togglePart(idx) {
      catalogItems[idx].checked = !catalogItems[idx].checked;
      renderChecklists();
    }

    async function postJson(url, body) {
      try {
        const res = await fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        });
        const data = await res.json().catch(() => null);
        return res.ok ? data : { _error: (data && data.detail) || ('HTTP ' + res.status) };
      } catch (e) {
        return { _error: String(e) };
      }
    }

    async function orderCurrentNode() {
      const node = PARTS_MAP[currentZone];
      showToast('Отправка заказа в BCC...', false);
      const res = await postJson('/api/part-orders', {
        user_id: 1,
        part_id: node.partId,
        supplier_id: 1,
        quantity: node.items.length,
        custom_price: node.total,
        item_title: node.title,
        payment_method: 'BCC_CARD',
        delivery_address: 'BCC Service: ' + node.title,
      });
      if (res && !res._error) {
        showToast(`Оформлено по узлу «${node.title}» (${node.totalText}). Заказ #${res.part_order_id} сохранён в БД.`, false);
      } else {
        showToast(`Ошибка: ${(res && res._error) || 'нет ответа сервера'}`, true);
      }
    }

    async function confirmTo() {
      const checked = toItems.filter(i => i.checked);
      const rawSum = checked.reduce((a, b) => a + b.price, 0);
      const discounted = Math.round(rawSum * 0.9);
      showToast('Оформление записи на ТО...', false);
      const res = await postJson('/api/part-orders', {
        user_id: 1,
        part_id: checked[0]?.partId || 4,
        supplier_id: 1,
        quantity: Math.max(1, checked.length),
        custom_price: discounted,
        item_title: 'Регламентное ТО (скидка BCC 10%)',
        payment_method: 'BCC_CARD',
        delivery_address: 'Заявка ТО',
      });
      const total = document.getElementById('to-total').textContent;
      if (res && !res._error) {
        showToast(`Запись на ТО (${total}) подтверждена. Чек #${res.part_order_id} сохранён в БД.`, false);
      } else {
        showToast(`Ошибка: ${(res && res._error) || 'нет ответа сервера'}`, true);
      }
    }

    async function orderParts() {
      const checked = catalogItems.filter(i => i.checked);
      const sum = checked.reduce((a, b) => a + b.price, 0);
      showToast('Оформление рассрочки BCC 0-0-12...', false);
      const res = await postJson('/api/part-orders', {
        user_id: 1,
        part_id: checked[0]?.partId || 5,
        supplier_id: 1,
        quantity: Math.max(1, checked.length),
        custom_price: sum,
        item_title: checked.map(c => c.name).join(', ') || 'Запчасти BCC Auto',
        payment_method: 'BCC_INSTALLMENT_0_0_12',
        delivery_address: 'г. Алматы, ул. Панфилова 98',
      });
      await postJson('/api/credit-applications', {
        user_id: 1,
        target_type: 'PART',
        car_id: activeCarId,
        part_order_id: res?.part_order_id,
        product_type: 'INSTALLMENT',
        total_amount: sum,
        down_payment: 0,
        term_months: 12,
        interest_rate: 0,
      });
      if (res && !res._error) {
        showToast(`Заказ запчастей #${res.part_order_id} на ${fmt(sum)} ₸ оформлен в рассрочку BCC 0-0-12.`, false);
      } else {
        showToast(`Ошибка: ${(res && res._error) || 'нет ответа сервера'}`, true);
      }
    }

    if (mv) {
      mv.addEventListener('load', () => {
        selectZone('wheel');
      });

      mv.addEventListener('click', (event) => {
        const hit = mv.materialFromPoint(event.clientX, event.clientY);
        if (hit) {
          selectZone(detectZoneByName(hit.name));
        }
      });
    }

    renderNode('wheel');
    renderChecklists();
  </script>
</body>
</html>
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS bank_accounts (
        account_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        account_name TEXT NOT NULL,
        iban TEXT UNIQUE,
        balance REAL DEFAULT 0,
        frozen_balance REAL DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    );

    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        merchant_name TEXT,
        reference_id TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (account_id) REFERENCES bank_accounts(account_id)
    );

    CREATE TABLE IF NOT EXISTS logistics_partners (
        partner_id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        legal_entity TEXT NOT NULL,
        license_info TEXT NOT NULL,
        auctions_supported TEXT NOT NULL,
        origin_regions TEXT NOT NULL,
        delivery_days_range TEXT NOT NULL,
        cargo_insurance TEXT NOT NULL,
        api_endpoint_url TEXT NOT NULL,
        api_status TEXT DEFAULT 'READY_FOR_WEBHOOK'
    );

    CREATE TABLE IF NOT EXISTS cars (
        car_id INTEGER PRIMARY KEY AUTOINCREMENT,
        partner_id INTEGER DEFAULT 1,
        brand TEXT NOT NULL,
        model TEXT NOT NULL,
        year INTEGER NOT NULL,
        vin TEXT UNIQUE,
        price REAL,
        mileage INTEGER,
        engine_type TEXT,
        transmission TEXT,
        drive_type TEXT,
        auction_source TEXT,
        carfax_status TEXT DEFAULT 'CLEAN_VERIFIED',
        route_label TEXT DEFAULT 'США → Грузия → Чёрное море → Каспий',
        image_url TEXT,
        model_3d_url TEXT,
        description TEXT,
        is_for_sale INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (partner_id) REFERENCES logistics_partners(partner_id)
    );

    CREATE TABLE IF NOT EXISTS orders_tracker (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        car_id INTEGER NOT NULL,
        partner_id INTEGER DEFAULT 1,
        current_stage INTEGER DEFAULT 1,
        tracking_number TEXT,
        container_booking TEXT,
        estimated_arrival TEXT,
        status_details TEXT,
        last_photo_url TEXT,
        total_kzt REAL NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        FOREIGN KEY (car_id) REFERENCES cars(car_id),
        FOREIGN KEY (partner_id) REFERENCES logistics_partners(partner_id)
    );

    CREATE TABLE IF NOT EXISTS tracker_history (
        history_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        checkpoint_name TEXT NOT NULL,
        passed_at TEXT DEFAULT CURRENT_TIMESTAMP,
        comment TEXT,
        source_partner_code TEXT DEFAULT 'BCC_SYSTEM',
        FOREIGN KEY (order_id) REFERENCES orders_tracker(order_id)
    );

    CREATE TABLE IF NOT EXISTS car_parts (
        part_id INTEGER PRIMARY KEY AUTOINCREMENT,
        car_id INTEGER NOT NULL,
        category TEXT,
        part_name TEXT NOT NULL,
        part_article TEXT,
        price REAL,
        mesh_node_name TEXT,
        coordinates_3d TEXT,
        description TEXT,
        FOREIGN KEY (car_id) REFERENCES cars(car_id)
    );

    CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        city TEXT,
        rating REAL DEFAULT 5.0,
        delivery_days INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS part_orders (
        part_order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        part_id INTEGER NOT NULL,
        supplier_id INTEGER NOT NULL,
        account_id INTEGER,
        quantity INTEGER DEFAULT 1,
        total_price REAL NOT NULL,
        payment_method TEXT DEFAULT 'BCC_CARD',
        order_status TEXT DEFAULT 'CONFIRMED',
        delivery_address TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        FOREIGN KEY (part_id) REFERENCES car_parts(part_id),
        FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
        FOREIGN KEY (account_id) REFERENCES bank_accounts(account_id)
    );

    CREATE TABLE IF NOT EXISTS credit_applications (
        application_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        account_id INTEGER,
        target_type TEXT NOT NULL,
        car_id INTEGER,
        part_order_id INTEGER,
        product_type TEXT NOT NULL,
        total_amount REAL NOT NULL,
        down_payment REAL DEFAULT 0,
        term_months INTEGER NOT NULL,
        interest_rate REAL DEFAULT 0,
        monthly_payment REAL NOT NULL,
        status TEXT DEFAULT 'APPROVED',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        FOREIGN KEY (account_id) REFERENCES bank_accounts(account_id),
        FOREIGN KEY (car_id) REFERENCES cars(car_id),
        FOREIGN KEY (part_order_id) REFERENCES part_orders(part_order_id)
    );

    CREATE TABLE IF NOT EXISTS insurances (
        insurance_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        car_id INTEGER NOT NULL,
        insurance_type TEXT,
        company_name TEXT,
        policy_number TEXT,
        start_date TEXT,
        end_date TEXT,
        cost REAL,
        info_text TEXT,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        FOREIGN KEY (car_id) REFERENCES cars(car_id)
    );

    CREATE TABLE IF NOT EXISTS user_garage (
        garage_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        car_id INTEGER NOT NULL,
        custom_name TEXT,
        license_plate TEXT,
        added_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        FOREIGN KEY (car_id) REFERENCES cars(car_id)
    );

    CREATE TABLE IF NOT EXISTS fines (
        fine_id INTEGER PRIMARY KEY AUTOINCREMENT,
        license_plate TEXT NOT NULL,
        violation_title TEXT NOT NULL,
        camera_location TEXT DEFAULT 'г. Алматы, пр. Аль-Фараби (Сергек)',
        protocol_number TEXT,
        amount REAL NOT NULL,
        discount_amount REAL NOT NULL,
        status TEXT DEFAULT 'UNPAID',
        issued_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    if cur.execute("SELECT COUNT(*) FROM logistics_partners").fetchone()[0] == 0:
        cur.executemany("""
        INSERT INTO logistics_partners (
            code, name, legal_entity, license_info, auctions_supported,
            origin_regions, delivery_days_range, cargo_insurance, api_endpoint_url
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                "w8_shipping",
                "W8 Shipping",
                "ТОО «W8Shipping KZ» (БЦ Quorum, Алматы)",
                "NVOCC / FMC США + ТОО РК (безналичные инвойсы)",
                "Copart, IAAI",
                "США (Лос-Анджелес, Нью-Джерси) → Поти → РК",
                "55–65 дней",
                "Полное карго-страхование + фото/видеоотчёты в портах",
                "https://api.w8shipping.kz/v1/cargo/vin-tracking"
            ),
            (
                "dnipro_llc",
                "Dnipro LLC",
                "Dnipro LLC (Roselle, NJ, USA)",
                "FMC / NVOCC, TSA, IATA, финансовый гарантийный бонд",
                "Copart, IAAI, дилерские площадки США",
                "США (все штаты) → Поти/Батуми → Алматы/Астана",
                "40–60 дней",
                "Страхование груза от склада в Нью-Джерси до СВХ в РК",
                "https://api.dniprollc.com/v1/containers/status"
            ),
            (
                "westmotors",
                "WestMotors",
                "ТОО «WestMotors Kazakhstan» (Алматы, Астана, Шымкент)",
                "Официальный импортёр РК, прямой договор и инвойс",
                "Copart, IAAI, Encar (Корея), Китай, ОАЭ",
                "США, Канада, Южная Корея, Китай → РК",
                "30–60 дней",
                "Калькулятор растаможки/утильсбора + карго-страховка",
                "https://api.westmotors.kz/v1/orders/vin-sync"
            ),
            (
                "carfast_express",
                "Carfast Express",
                "Carfast Express Logistics",
                "Дилерский доступ Manheim + лицензированный брокер",
                "Manheim (закрытые торги), Copart, IAAI",
                "США → Грузия → Чёрное море → Каспий",
                "45–60 дней",
                "Расширенный отчёт CarFax / AutoCheck + страховка залога",
                "https://api.carfast.express/v1/tracking/lot"
            ),
            (
                "auction_auto",
                "AuctionAuto",
                "ТОО «AuctionAuto KZ» (пр. Достык, 202, Алматы)",
                "Опыт с 2003 г., официальный офис и депозитный контур РК",
                "Copart, IAAI, Manheim, Китай (EV), Корея",
                "США, Китай, Корея → Каспийский коридор → РК",
                "35–60 дней",
                "Контроль Title / Bill of Lading + страхование в пути",
                "https://api.auctionauto.kz/v1/cabinet/webhook"
            ),
        ])

    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (full_name, phone, email) VALUES (?, ?, ?)",
            ("Жұмабек Темірлан", "+7 707 000 00 00", "temirlan@bcc-demo.kz"),
        )
        cur.execute(
            "INSERT INTO bank_accounts (user_id, account_name, iban, balance, frozen_balance) VALUES (?, ?, ?, ?, ?)",
            (1, "BCC Iron Card KZT", "KZ868562203109876543", 35000000.0, 0.0),
        )

    if cur.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO suppliers (name, city, rating, delivery_days) VALUES (?, ?, ?, ?)",
            [
                ("BCC Auto Parts Hub Almaty", "Алматы", 4.9, 1),
                ("Korea OEM Express", "Алматы / Сеул", 4.8, 4),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM cars").fetchone()[0] == 0:
        cur.executemany("""
        INSERT INTO cars (
            partner_id, brand, model, year, vin, price, mileage, engine_type, transmission,
            drive_type, auction_source, carfax_status, route_label, image_url, model_3d_url, description, is_for_sale
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, [
            (
                1, "Toyota", "Camry SE", 2023, "4T1G11AK8PU123456", 18500.0, 14200,
                "2.5L Бензин", "АКПП", "FWD", "Copart (W8 Shipping)", "CLEAN_CARFAX_VERIFIED",
                "США → Грузия → Чёрное море → Каспий",
                "https://images.unsplash.com/photo-1621007947382-bb3c3994e3fb?w=800",
                "/static/car.glb",
                "Партнёр W8 Shipping. Выгода ~32% от рынка РК, заводской окрас, фотоотчёт с терминала Нью-Джерси."
            ),
            (
                3, "Hyundai", "Tucson Prime", 2024, "KM8JB3AE4PU654321", 19500.0, 9800,
                "2.0L Бензин", "АКПП", "AWD", "Encar Korea (WestMotors)", "CLEAN_AUTOCHECK_VERIFIED",
                "Корея → Грузия → Каспий",
                "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=800",
                "/static/car.glb",
                "Партнёр WestMotors. Полный расчёт растаможки и утильсбора под ключ для автокредита БЦК."
            ),
            (
                4, "Kia", "K5 Luxe", 2023, "5XXG64J29PG112233", 17800.0, 24000,
                "2.0L Бензин", "АКПП", "FWD", "Manheim (Carfast Express)", "MANHEIM_NO_ACCIDENT",
                "США → Грузия → Чёрное море → Каспий",
                "https://images.unsplash.com/photo-1619767886558-efdc259cde1a?w=800",
                "/static/car.glb",
                "Партнёр Carfast Express. Закрытый аукцион небитых авто Manheim, чистый залоговый профиль."
            ),
            (
                5, "Zeekr", "001 Long Range", 2024, "L6T79T2E5PN009988", 27500.0, 1200,
                "Electro 4WD", "Редуктор", "AWD", "AuctionAuto EV Corridor", "TITLE_AND_BOL_READY",
                "Китай / США → Каспий → Алматы",
                "https://images.unsplash.com/photo-1593941707882-a5bba14938c7?w=800",
                "/static/car.glb",
                "Партнёр AuctionAuto. Передача экспортных документов Title и коносамента по API в БЦК."
            ),
        ])

        cur.executemany("""
        INSERT INTO car_parts (
            car_id, category, part_name, part_article, price, mesh_node_name, coordinates_3d, description
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (1, "Кузов", "Передний бампер SE", "52119-0X938", 185000, "Front_Bumper_Mesh", "0.0, 0.45, 2.15", "Оригинал под покраску"),
            (1, "Оптика", "Фара LED левая", "81150-06D70", 240000, "Headlight_L_Mesh", "-0.72, 0.68, 1.98", "Светодиодная оптика USA"),
            (1, "Ходовая", "Амортизатор передний KYB", "339365", 48000, "Suspension_FL_Mesh", "-0.78, 0.35, 1.35", "Усиленная стойка"),
            (2, "ТО и фильтры", "Комплект ТО (масло + 3 фильтра)", "HYU-KIT-20", 36500, "Engine_Hood_Mesh", "0.0, 0.85, 1.40", "Оригинальные расходники"),
            (3, "ТО и фильтры", "Тормозные колодки передние OEM", "58101-L2A00", 29000, "Wheel_FL_Mesh", "-0.80, 0.32, 1.42", "Керамический состав"),
        ])

    conn.commit()
    conn.close()


init_db()


@app.on_event("startup")
def on_startup():
    init_db()


def calc_turnkey_kzt(usd_price: float, usd_rate: float = 495.0) -> dict:
    car_kzt = round((usd_price or 0) * usd_rate)
    delivery_kzt = 950000
    customs_kzt = 2300000
    buffer_3pct = round(customs_kzt * 0.03)
    total_kzt = car_kzt + delivery_kzt + customs_kzt + buffer_3pct
    return {
        "usd_rate": usd_rate,
        "car_kzt": car_kzt,
        "delivery_kzt": delivery_kzt,
        "customs_kzt": customs_kzt,
        "buffer_3pct_kzt": buffer_3pct,
        "total_kzt": total_kzt,
    }


def build_tracker_payload(conn: sqlite3.Connection, order_id: int) -> dict:
    order = conn.execute("SELECT * FROM orders_tracker WHERE order_id = ?", (order_id,)).fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    car = conn.execute("SELECT * FROM cars WHERE car_id = ?", (order["car_id"],)).fetchone()
    partner = conn.execute(
        "SELECT * FROM logistics_partners WHERE partner_id = ?", (order["partner_id"] or 1,)
    ).fetchone()
    history_rows = conn.execute(
        "SELECT * FROM tracker_history WHERE order_id = ? ORDER BY history_id ASC", (order_id,)
    ).fetchall()

    stage = order["current_stage"]
    total = round(order["total_kzt"])
    released_pct = sum(cp["tranche_pct"] for cp in CHECKPOINTS if cp["stage"] <= stage)
    released_kzt = round(total * released_pct / 100)
    frozen_kzt = total - released_kzt
    car_progress_pct = round((stage - 1) / (len(CHECKPOINTS) - 1) * 100)

    checkpoints = []
    for cp in CHECKPOINTS:
        hist = next((dict(h) for h in history_rows if h["checkpoint_name"] == cp["name"]), None)
        checkpoints.append({
            "step": cp["stage"],
            "label": cp["name"],
            "sub": cp["comment"],
            "tranche_pct": cp["tranche_pct"],
            "tranche_kzt": round(total * cp["tranche_pct"] / 100),
            "done": cp["stage"] <= stage,
            "active": cp["stage"] == stage,
            "passed_at": hist["passed_at"] if hist else None,
        })

    return {
        "order_id": order["order_id"],
        "tracking_number": order["tracking_number"],
        "container_booking": order["container_booking"],
        "estimated_arrival": order["estimated_arrival"],
        "status_details": order["status_details"],
        "last_photo_url": order["last_photo_url"],
        "partner": dict(partner) if partner else None,
        "car": dict(car),
        "total_kzt": total,
        "current_stage": stage,
        "car_progress_pct": car_progress_pct,
        "released_pct": released_pct,
        "released_kzt": released_kzt,
        "frozen_kzt": frozen_kzt,
        "is_completed": stage == 5,
        "checkpoints": checkpoints,
        "history": [dict(h) for h in history_rows],
    }


def apply_stage_transition(conn: sqlite3.Connection, order: sqlite3.Row, next_stage: int, comment_override: Optional[str] = None, source_code: str = "BCC_SYSTEM"):
    cp = CHECKPOINTS[next_stage - 1]
    comment = comment_override or cp["comment"]
    tranche_kzt = round(order["total_kzt"] * cp["tranche_pct"] / 100)

    conn.execute(
        "UPDATE orders_tracker SET current_stage = ?, status_details = ? WHERE order_id = ?",
        (next_stage, comment, order["order_id"]),
    )
    conn.execute(
        "INSERT INTO tracker_history (order_id, checkpoint_name, comment, source_partner_code) VALUES (?, ?, ?, ?)",
        (order["order_id"], cp["name"], comment, source_code),
    )

    acc = conn.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (order["user_id"],)).fetchone()
    if acc:
        conn.execute(
            "UPDATE bank_accounts SET frozen_balance = MAX(0, frozen_balance - ?) WHERE account_id = ?",
            (tranche_kzt, acc["account_id"]),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, category, amount, merchant_name, reference_id) VALUES (?, ?, ?, ?, ?)",
            (acc["account_id"], f"AUTO_ESCROW_TRANCHE_{next_stage}", -tranche_kzt, f"Транш {cp['name']} ({source_code})", f"ORD-{order['order_id']}"),
        )

    if next_stage == 5:
        car = conn.execute("SELECT * FROM cars WHERE car_id = ?", (order["car_id"],)).fetchone()
        conn.execute(
            "INSERT INTO user_garage (user_id, car_id, custom_name, license_plate) VALUES (?, ?, ?, ?)",
            (order["user_id"], order["car_id"], f"{car['brand']} {car['model']}", "02 777 BCC"),
        )
        start_dt = datetime.now().strftime("%Y-%m-%d")
        end_dt = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
        conn.execute("""
        INSERT INTO insurances (
            user_id, car_id, insurance_type, company_name, policy_number, start_date, end_date, cost, info_text
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order["user_id"], order["car_id"], "ОГПО ВТС + КАСКО Лайт", "BCC Insurance",
            f"BCC-INS-{9000 + order['order_id']}", start_dt, end_dt, 145000,
            "Залоговый полис оформлен автоматически при получении авто в РК"
        ))


# ---------- Pydantic-модели ----------

class OrderCreate(BaseModel):
    user_id: int = 1
    car_id: int
    partner_id: Optional[int] = None


class PartnerTrackingWebhook(BaseModel):
    vin_or_tracking: str
    new_stage: int
    container_booking: Optional[str] = None
    comment: Optional[str] = None
    photo_url: Optional[str] = None


class GarageAddRequest(BaseModel):
    model: str
    license_plate: str
    custom_name: Optional[str] = None
    year: Optional[int] = 2023
    user_id: Optional[int] = 1
    car_id: Optional[int] = None


class InsuranceCreate(BaseModel):
    user_id: int = 1
    car_id: int = 1
    insurance_type: str
    company_name: Optional[str] = "BCC Insurance"
    cost: float
    info_text: Optional[str] = None


class PartOrderCreate(BaseModel):
    user_id: int = 1
    part_id: int = 1
    supplier_id: int = 1
    quantity: int = 1
    custom_price: Optional[float] = None
    item_title: Optional[str] = None
    payment_method: str = "BCC_CARD"
    delivery_address: Optional[str] = "г. Алматы, ул. Панфилова 98"


class CreditApplicationCreate(BaseModel):
    user_id: int = 1
    target_type: str = "CAR"
    car_id: Optional[int] = None
    part_order_id: Optional[int] = None
    product_type: str = "LEASING"
    total_amount: float
    down_payment: float = 0
    term_months: int = 36
    interest_rate: float = 12.5


class FineWebhookPayload(BaseModel):
    license_plate: str = "001 BCC 02"
    violation_title: str = "Превышение скорости на 10–20 км/ч (ст. 592 ч.1 КоАП РК)"
    camera_location: str = "г. Алматы, пр. Аль-Фараби — ул. Фурманова (АПК Сергек)"
    amount: float = 18460.0


# ---------- Эндпоинты ----------

@app.get("/api/partners", tags=["Logistics Partners API"])
def get_logistics_partners():
    conn = get_db()
    rows = conn.execute("SELECT * FROM logistics_partners ORDER BY partner_id ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/webhooks/partners/{partner_code}/tracking", tags=["Logistics Partners API"])
def partner_tracking_webhook(partner_code: str, payload: PartnerTrackingWebhook):
    conn = get_db()
    partner = conn.execute("SELECT * FROM logistics_partners WHERE code = ?", (partner_code,)).fetchone()
    if not partner:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Партнёр '{partner_code}' не зарегистрирован в BCC Auto")

    order = conn.execute("""
        SELECT o.* FROM orders_tracker o
        JOIN cars c ON o.car_id = c.car_id
        WHERE o.tracking_number = ? OR c.vin = ?
        ORDER BY o.order_id DESC LIMIT 1
    """, (payload.vin_or_tracking, payload.vin_or_tracking)).fetchone()

    if not order:
        conn.close()
        raise HTTPException(status_code=404, detail="Активный заказ по этому VIN / трек-номеру не найден")

    target_stage = max(1, min(5, payload.new_stage))
    if payload.container_booking:
        conn.execute(
            "UPDATE orders_tracker SET container_booking = ? WHERE order_id = ?",
            (payload.container_booking, order["order_id"]),
        )
    if payload.photo_url:
        conn.execute(
            "UPDATE orders_tracker SET last_photo_url = ? WHERE order_id = ?",
            (payload.photo_url, order["order_id"]),
        )

    if target_stage > order["current_stage"]:
        for st in range(order["current_stage"] + 1, target_stage + 1):
            apply_stage_transition(
                conn,
                order,
                st,
                comment_override=payload.comment if st == target_stage else None,
                source_code=partner["code"].upper(),
            )
            order = conn.execute("SELECT * FROM orders_tracker WHERE order_id = ?", (order["order_id"],)).fetchone()

    conn.commit()
    res = build_tracker_payload(conn, order["order_id"])
    conn.close()
    return {"webhook_accepted_from": partner["name"], "tracker": res}


@app.get("/api/users/{user_id}/bank", tags=["BCC Bank Core"])
def get_user_bank(user_id: int):
    conn = get_db()
    acc = conn.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (user_id,)).fetchone()
    txs = []
    if acc:
        txs = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM transactions WHERE account_id = ? ORDER BY transaction_id DESC LIMIT 20",
                (acc["account_id"],),
            ).fetchall()
        ]
    conn.close()
    return {"account": dict(acc) if acc else None, "transactions": txs}


@app.get("/api/cars", tags=["Catalog"])
def get_cars():
    conn = get_db()
    rows = conn.execute("""
        SELECT c.*, p.name AS partner_name, p.code AS partner_code, p.license_info AS partner_license
        FROM cars c
        LEFT JOIN logistics_partners p ON c.partner_id = p.partner_id
        WHERE c.is_for_sale = 1
    """).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["pricing"] = calc_turnkey_kzt(d["price"])
        out.append(d)
    return out


@app.get("/api/cars/{car_id}/parts", tags=["3D & Parts"])
def get_car_parts(car_id: int):
    conn = get_db()
    rows = conn.execute("SELECT * FROM car_parts WHERE car_id = ?", (car_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/suppliers", tags=["3D & Parts"])
def get_suppliers():
    conn = get_db()
    rows = conn.execute("SELECT * FROM suppliers").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/orders", tags=["Orders & Tracker"])
def create_order(payload: OrderCreate):
    conn = get_db()
    car = conn.execute("SELECT * FROM cars WHERE car_id = ?", (payload.car_id,)).fetchone()
    if not car:
        conn.close()
        raise HTTPException(status_code=404, detail="Авто не найдено")

    partner_id = payload.partner_id or car["partner_id"] or 1
    partner = conn.execute("SELECT * FROM logistics_partners WHERE partner_id = ?", (partner_id,)).fetchone()

    pricing = calc_turnkey_kzt(car["price"])
    total_kzt = pricing["total_kzt"]
    first_cp = CHECKPOINTS[0]
    first_tranche = round(total_kzt * first_cp["tranche_pct"] / 100)
    escrow_hold = total_kzt - first_tranche
    eta = (datetime.now() + timedelta(days=45)).strftime("%Y-%m-%d")

    cur = conn.execute("""
    INSERT INTO orders_tracker (
        user_id, car_id, partner_id, current_stage, tracking_number, container_booking, estimated_arrival, status_details, total_kzt
    ) VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?)
    """, (
        payload.user_id, payload.car_id, partner_id,
        f"BCC-TRK-{1000 + payload.car_id}",
        f"CONT-{(partner['code'] if partner else 'W8').upper()}-40HC",
        eta,
        f"[{partner['name'] if partner else 'W8 Shipping'}] {first_cp['comment']}",
        total_kzt,
    ))
    order_id = cur.lastrowid

    conn.execute(
        "INSERT INTO tracker_history (order_id, checkpoint_name, comment, source_partner_code) VALUES (?, ?, ?, ?)",
        (order_id, first_cp["name"], first_cp["comment"], (partner["code"] if partner else "w8_shipping").upper()),
    )

    acc = conn.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (payload.user_id,)).fetchone()
    if acc:
        conn.execute(
            "UPDATE bank_accounts SET balance = MAX(0, balance - ?), frozen_balance = frozen_balance + ? WHERE account_id = ?",
            (total_kzt, escrow_hold, acc["account_id"]),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, category, amount, merchant_name, reference_id) VALUES (?, ?, ?, ?, ?)",
            (acc["account_id"], "AUTO_ESCROW_TRANCHE_1", -first_tranche, f"{partner['name'] if partner else 'BCC Partner'}: {car['brand']} {car['model']}", f"ORD-{order_id}"),
        )

    conn.commit()
    res = build_tracker_payload(conn, order_id)
    conn.close()
    return res


@app.get("/api/orders/{order_id}", tags=["Orders & Tracker"])
def get_order(order_id: int):
    conn = get_db()
    res = build_tracker_payload(conn, order_id)
    conn.close()
    return res


@app.get("/api/users/{user_id}/latest-order", tags=["Orders & Tracker"])
def get_user_latest_order(user_id: int):
    conn = get_db()
    order = conn.execute(
        "SELECT order_id FROM orders_tracker WHERE user_id = ? ORDER BY order_id DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    if not order:
        conn.close()
        raise HTTPException(status_code=404, detail="У пользователя пока нет заказов")
    res = build_tracker_payload(conn, order["order_id"])
    conn.close()
    return res


@app.post("/api/orders/{order_id}/next", tags=["Orders & Tracker"])
def advance_order(order_id: int):
    conn = get_db()
    order = conn.execute("SELECT * FROM orders_tracker WHERE order_id = ?", (order_id,)).fetchone()
    if not order:
        conn.close()
        raise HTTPException(status_code=404, detail="Заказ не найден")

    if order["current_stage"] < 5:
        apply_stage_transition(conn, order, order["current_stage"] + 1)
        conn.commit()

    res = build_tracker_payload(conn, order_id)
    conn.close()
    return res


@app.post("/api/users/{user_id}/garage", tags=["Garage"])
def add_user_garage_car(user_id: int, payload: GarageAddRequest):
    parts = payload.model.strip().split(" ", 1)
    brand = parts[0] if parts else "Auto"
    model_name = parts[1] if len(parts) > 1 else payload.model

    conn = get_db()
    cur = conn.cursor()

    car_id = payload.car_id
    if not car_id:
        existing = cur.execute(
            "SELECT car_id FROM cars WHERE LOWER(brand) = LOWER(?) LIMIT 1", (brand,)
        ).fetchone()
        if existing:
            car_id = existing["car_id"]
        else:
            cur.execute(
                """
                INSERT INTO cars (brand, model, year, vin, price, mileage, engine_type, transmission, drive_type, is_for_sale)
                VALUES (?, ?, ?, ?, 0, 0, '2.0L', 'АКПП', 'FWD', 0)
                """,
                (brand, model_name, payload.year or 2023, f"KZ-PRIV-{int(datetime.now().timestamp())}"),
            )
            car_id = cur.lastrowid

    cur.execute(
        """
        INSERT INTO user_garage (user_id, car_id, custom_name, license_plate)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, car_id, payload.custom_name or payload.model, payload.license_plate),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()

    return {
        "id": new_id,
        "garage_id": new_id,
        "user_id": user_id,
        "car_id": car_id,
        "brand": brand,
        "model": model_name,
        "custom_name": payload.custom_name or payload.model,
        "license_plate": payload.license_plate,
        "year": payload.year or 2023,
    }


@app.get("/api/users/{user_id}/garage", tags=["Garage"])
def get_user_garage(user_id: int):
    conn = get_db()
    rows = conn.execute("""
    SELECT g.*, c.brand, c.model, c.year, c.vin, c.image_url, c.model_3d_url
    FROM user_garage g
    JOIN cars c ON g.car_id = c.car_id
    WHERE g.user_id = ?
    ORDER BY g.garage_id DESC
    """, (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.delete("/api/users/{user_id}/garage/{garage_id}", tags=["Garage"])
def delete_user_garage_car(user_id: int, garage_id: int):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM user_garage WHERE user_id = ? AND garage_id = ?",
        (user_id, garage_id),
    )
    deleted = cur.rowcount
    conn.commit()
    conn.close()
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Автомобиль в гараже не найден")
    return {"status": "deleted", "garage_id": garage_id}


@app.post("/api/insurances", tags=["Insurance"])
def create_insurance(payload: InsuranceCreate):
    conn = get_db()
    cur = conn.cursor()
    info_text = payload.info_text or "Полис оформлен онлайн в BCC Auto"

    existing = cur.execute(
        """
        SELECT insurance_id, policy_number, end_date
        FROM insurances
        WHERE user_id = ? AND car_id = ? AND insurance_type = ? AND info_text = ?
        ORDER BY insurance_id DESC LIMIT 1
        """,
        (
            payload.user_id,
            payload.car_id or 1,
            payload.insurance_type,
            info_text,
        ),
    ).fetchone()

    if existing:
        conn.close()
        raise HTTPException(
            status_code=409,
            detail=f"Полис «{payload.insurance_type}» уже оформлен (№ {existing['policy_number']}, действует до {existing['end_date']})",
        )

    start_dt = datetime.now().strftime("%Y-%m-%d")
    end_dt = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
    policy_num = f"BCC-INS-{int(datetime.now().timestamp()) % 100000}"

    cur.execute(
        """
        INSERT INTO insurances (
            user_id, car_id, insurance_type, company_name, policy_number, start_date, end_date, cost, info_text
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.user_id,
            payload.car_id or 1,
            payload.insurance_type,
            payload.company_name,
            policy_num,
            start_dt,
            end_dt,
            payload.cost,
            info_text,
        ),
    )
    ins_id = cur.lastrowid

    acc = cur.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (payload.user_id,)).fetchone()
    if acc:
        cur.execute(
            "UPDATE bank_accounts SET balance = MAX(0, balance - ?) WHERE account_id = ?",
            (payload.cost, acc["account_id"]),
        )
        cur.execute(
            "INSERT INTO transactions (account_id, category, amount, merchant_name, reference_id) VALUES (?, ?, ?, ?, ?)",
            (acc["account_id"], "INSURANCE", -payload.cost, payload.company_name, policy_num),
        )

    conn.commit()
    conn.close()
    return {"insurance_id": ins_id, "policy_number": policy_num, "start_date": start_dt, "end_date": end_dt}


@app.get("/api/users/{user_id}/insurances", tags=["Insurance"])
def get_user_insurances(user_id: int):
    conn = get_db()
    rows = conn.execute("""
    SELECT i.*, c.brand, c.model, c.vin
    FROM insurances i
    JOIN cars c ON i.car_id = c.car_id
    WHERE i.user_id = ?
    ORDER BY i.insurance_id DESC
    """, (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/part-orders", tags=["3D & Parts"])
def create_part_order(payload: PartOrderCreate):
    conn = get_db()
    cur = conn.cursor()
    part = cur.execute("SELECT * FROM car_parts WHERE part_id = ?", (payload.part_id,)).fetchone()
    if not part:
        part = cur.execute("SELECT * FROM car_parts ORDER BY part_id ASC LIMIT 1").fetchone()
    if not part:
        conn.close()
        raise HTTPException(status_code=404, detail="Справочник запчастей пуст")

    real_part_id = part["part_id"]
    total_price = round(payload.custom_price) if payload.custom_price is not None else round((part["price"] or 0) * payload.quantity)
    merchant_label = payload.item_title or part["part_name"]

    acc = cur.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (payload.user_id,)).fetchone()
    account_id = acc["account_id"] if acc else None

    cur.execute("""
    INSERT INTO part_orders (
        user_id, part_id, supplier_id, account_id, quantity, total_price, payment_method, order_status, delivery_address
    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'PAID', ?)
    """, (
        payload.user_id, real_part_id, payload.supplier_id, account_id,
        payload.quantity, total_price, payload.payment_method, payload.delivery_address
    ))
    po_id = cur.lastrowid

    if acc:
        cur.execute("UPDATE bank_accounts SET balance = MAX(0, balance - ?) WHERE account_id = ?", (total_price, account_id))
        cur.execute(
            "INSERT INTO transactions (account_id, category, amount, merchant_name, reference_id) VALUES (?, ?, ?, ?, ?)",
            (account_id, "AUTO_PARTS", -total_price, merchant_label, f"PART-{po_id}"),
        )

    conn.commit()
    conn.close()
    return {"part_order_id": po_id, "total_price": total_price, "order_status": "PAID"}

@app.get("/api/users/{user_id}/part-orders", tags=["3D & Parts"])
def get_user_part_orders(user_id: int):
    conn = get_db()
    rows = conn.execute("""
    SELECT
        po.part_order_id,
        po.user_id,
        po.part_id,
        po.quantity,
        po.total_price,
        po.payment_method,
        po.order_status,
        po.delivery_address,
        po.created_at,
        cp.part_name,
        cp.part_article,
        cp.category,
        s.name AS supplier_name,
        s.city AS supplier_city,
        t.merchant_name AS custom_title
    FROM part_orders po
    LEFT JOIN car_parts cp ON po.part_id = cp.part_id
    LEFT JOIN suppliers s ON po.supplier_id = s.supplier_id
    LEFT JOIN transactions t ON t.reference_id = ('PART-' || po.part_order_id)
    WHERE po.user_id = ?
    ORDER BY po.part_order_id DESC
    """, (user_id,)).fetchall()
    conn.close()

    out = []
    for r in rows:
        d = dict(r)
        d["display_title"] = d["custom_title"] or d["part_name"]
        out.append(d)
    return out

@app.post("/api/credit-applications", tags=["BCC Bank Core"])
def create_credit_application(payload: CreditApplicationCreate):
    conn = get_db()
    cur = conn.cursor()
    acc = cur.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (payload.user_id,)).fetchone()
    account_id = acc["account_id"] if acc else None

    principal = max(0.0, payload.total_amount - payload.down_payment)
    monthly_rate = (payload.interest_rate / 100.0) / 12.0
    if monthly_rate > 0 and payload.term_months > 0:
        monthly_payment = round(
            principal * (monthly_rate * (1 + monthly_rate) ** payload.term_months)
            / ((1 + monthly_rate) ** payload.term_months - 1)
        )
    else:
        monthly_payment = round(principal / max(1, payload.term_months))

    cur.execute("""
    INSERT INTO credit_applications (
        user_id, account_id, target_type, car_id, part_order_id, product_type,
        total_amount, down_payment, term_months, interest_rate, monthly_payment, status
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED')
    """, (
        payload.user_id, account_id, payload.target_type, payload.car_id, payload.part_order_id,
        payload.product_type, payload.total_amount, payload.down_payment,
        payload.term_months, payload.interest_rate, monthly_payment
    ))
    app_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {
        "application_id": app_id,
        "status": "APPROVED",
        "monthly_payment": monthly_payment,
        "term_months": payload.term_months,
    }


@app.post("/api/webhooks/mvd/fines", tags=["MVD / ERAP Fines API"])
def receive_mvd_fine_webhook(payload: FineWebhookPayload):
    conn = get_db()
    cur = conn.cursor()
    clean_plate = " ".join(payload.license_plate.upper().split())
    protocol_num = f"ERAP-{int(datetime.now().timestamp()) % 1000000}"
    discount_amount = round(payload.amount * 0.5)

    cur.execute(
        """
        INSERT INTO fines (
            license_plate, violation_title, camera_location, protocol_number, amount, discount_amount, status
        ) VALUES (?, ?, ?, ?, ?, ?, 'UNPAID')
        """,
        (
            clean_plate,
            payload.violation_title,
            payload.camera_location,
            protocol_num,
            payload.amount,
            discount_amount,
        ),
    )
    fine_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {
        "webhook_accepted_from": "АПК Сергек / ЕРАП МВД РК",
        "fine_id": fine_id,
        "protocol_number": protocol_num,
        "license_plate": clean_plate,
        "amount": payload.amount,
        "discount_amount_50pct": discount_amount,
        "status": "UNPAID",
    }


@app.get("/api/fines", tags=["MVD / ERAP Fines API"])
def get_car_fines(license_plate: str):
    conn = get_db()
    clean_plate = " ".join(license_plate.upper().split())
    rows = conn.execute(
        """
        SELECT * FROM fines
        WHERE REPLACE(UPPER(license_plate), ' ', '') = REPLACE(?, ' ', '')
          AND status = 'UNPAID'
        ORDER BY fine_id DESC
        """,
        (clean_plate,),
    ).fetchall()
    conn.close()
    items = [dict(r) for r in rows]
    total_due = sum(r["discount_amount"] for r in items)
    return {
        "license_plate": clean_plate,
        "unpaid_count": len(items),
        "total_due_kzt": round(total_due),
        "items": items,
    }


@app.post("/api/fines/pay", tags=["MVD / ERAP Fines API"])
def pay_car_fines(license_plate: str, user_id: int = 1):
    conn = get_db()
    cur = conn.cursor()
    clean_plate = " ".join(license_plate.upper().split())
    rows = cur.execute(
        """
        SELECT * FROM fines
        WHERE REPLACE(UPPER(license_plate), ' ', '') = REPLACE(?, ' ', '')
          AND status = 'UNPAID'
        """,
        (clean_plate,),
    ).fetchall()

    if not rows:
        conn.close()
        return {"status": "NO_FINES", "paid_count": 0, "paid_amount": 0}

    total_paid = round(sum(r["discount_amount"] for r in rows))
    cur.execute(
        """
        UPDATE fines SET status = 'PAID'
        WHERE REPLACE(UPPER(license_plate), ' ', '') = REPLACE(?, ' ', '')
          AND status = 'UNPAID'
        """,
        (clean_plate,),
    )

    acc = cur.execute("SELECT * FROM bank_accounts WHERE user_id = ? LIMIT 1", (user_id,)).fetchone()
    if acc:
        cur.execute(
            "UPDATE bank_accounts SET balance = MAX(0, balance - ?) WHERE account_id = ?",
            (total_paid, acc["account_id"]),
        )
        cur.execute(
            "INSERT INTO transactions (account_id, category, amount, merchant_name, reference_id) VALUES (?, ?, ?, ?, ?)",
            (acc["account_id"], "MVD_FINES", -total_paid, f"Оплата штрафов ЕРАП ({clean_plate})", f"FINE-{clean_plate}"),
        )

    conn.commit()
    conn.close()
    return {"status": "PAID", "paid_count": len(rows), "paid_amount": total_paid}