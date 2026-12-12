import { loadLocal } from '../../src/shared/api/platform';
import {
  API_BASE,
  syncCarParts,
  syncCreatePartOrder,
  syncCreateCreditApplication,
} from '../../src/shared/api/bccApi';

function goBackScreen() {
  my.navigateBack({
    fail: () => {
      my.switchTab({ url: '/pages/index/index' });
    },
  });
}

interface PartRow {
  name: string;
  sku: string;
  priceText: string;
}

interface PartDetail {
  partId: number;
  title: string;
  totalText: string;
  cta: string;
  items: PartRow[];
}

type ZoneKey = 'body' | 'glass' | 'engine' | 'wheel';

const PARTS_MAP: Record<ZoneKey, PartDetail> = {
  body: {
    partId: 1,
    title: 'Кузов и ЛКП',
    totalText: '303 000 ₸',
    cta: 'Оформить по узлу кузова',
    items: [
      { name: 'Передний бампер', sku: 'BDY-BMP-F', priceText: '165 000 ₸' },
      { name: 'Задний бампер', sku: 'BDY-BMP-R', priceText: '122 000 ₸' },
      { name: 'Набор полировальных паст и воска', sku: 'BDY-POL-01', priceText: '16 000 ₸' },
    ],
  },
  glass: {
    partId: 2,
    title: 'Остекление и датчики',
    totalText: '18 200 ₸',
    cta: 'Оформить по узлу остекления',
    items: [
      { name: 'Щётки стеклоочистителя комплект', sku: '85212-33210', priceText: '12 200 ₸' },
      { name: 'Кронштейн и датчик стекла', sku: 'SNS-GLS-01', priceText: '6 000 ₸' },
    ],
  },
  engine: {
    partId: 4,
    title: 'Капотный отсек и ДВС',
    totalText: '44 700 ₸',
    cta: 'Оформить по узлу ДВС',
    items: [
      { name: 'Масло моторное 5W-30', sku: '08880-83714', priceText: '24 500 ₸' },
      { name: 'Фильтр масляный', sku: '90915-YZZD4', priceText: '6 200 ₸' },
      { name: 'Ремень приводной / ролики', sku: 'ENG-BLT-04', priceText: '14 000 ₸' },
    ],
  },
  wheel: {
    partId: 3,
    title: 'Колёса и ходовая часть',
    totalText: '78 000 ₸',
    cta: 'Оформить по узлу колёс',
    items: [
      { name: 'Колодки тормозные передние', sku: '04465-33471', priceText: '34 000 ₸' },
      { name: 'Тормозной диск (пара)', sku: 'BRK-DSC-02', priceText: '28 000 ₸' },
      { name: 'Шина / балансировочный комплект', sku: 'WHL-SET-04', priceText: '16 000 ₸' },
    ],
  },
};

function isZoneKey(val: unknown): val is ZoneKey {
  return val === 'body' || val === 'glass' || val === 'engine' || val === 'wheel';
}

function normalizeZone(rawZone: unknown): ZoneKey | null {
  if (rawZone === 'cabin') return 'glass';
  if (isZoneKey(rawZone)) return rawZone;
  return null;
}

function formatMoney(num: number): string {
  return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
}

Page({
  data: {
    carId: 1,
    activeTab: '3d',
    carTitle: 'Toyota Camry · 777 ABC 02',
    viewerUrl: `${API_BASE}/3d-viewer`,
    angle: 'iso',
    lightsOn: true,
    selectedPartKey: 'wheel' as ZoneKey,
    activePart: PARTS_MAP.wheel,
    resultMessage: '',

    toList: [
      { id: 't1', partId: 4, name: 'Масло моторное 5W-30 + фильтр', note: 'Позиция ТО', price: 28500, priceText: '28 500 ₸', checked: true },
      { id: 't2', partId: 4, name: 'Фильтр салонный', note: 'Позиция ТО', price: 9200, priceText: '9 200 ₸', checked: true },
      { id: 't3', partId: 3, name: 'Комплект расходников ходовой', note: 'Позиция ТО', price: 14000, priceText: '14 000 ₸', checked: true },
    ],
    toTotalText: '46 530',

    partsList: [
      { id: 'p1', partId: 5, name: 'Колодки тормозные передние', sku: '58101-D7A00', price: 34000, priceText: '34 000 ₸', checked: true },
      { id: 'p2', partId: 4, name: 'Фильтр воздушный двигателя', sku: '28113-D3300', price: 11500, priceText: '11 500 ₸', checked: true },
      { id: 'p3', partId: 4, name: 'Свечи зажигания (комплект 4 шт.)', sku: '18846-11070', price: 26800, priceText: '26 800 ₸', checked: false },
    ],
    partsTotalText: '45 500',
  },

  async onLoad(query: any) {
    let saved: any = loadLocal('bcc_active_car');
    try {
      const activeRes = my.getStorageSync({ key: 'bcc_active_car' });
      if (activeRes && activeRes.data) saved = activeRes.data;
    } catch {}

    const carId = Number((query && query.carId) || (saved && saved.carId) || 1);

    this.setData({ carId });
    if (saved) {
      this.setData({ carTitle: `${saved.model} · ${saved.plate} ${saved.region}` });
    }
    if (query && query.tab) {
      this.setData({ activeTab: query.tab });
    }

    await syncCarParts(carId);
  },
  
  onViewerMessage(e: any) {
    const zone = normalizeZone(e && e.detail && e.detail.zone);
    if (!zone) return;
    this.setData({
      selectedPartKey: zone,
      activePart: PARTS_MAP[zone],
      resultMessage: '',
    });
  },

  onSwitchTab(e: any) {
    this.setData({ activeTab: e.currentTarget.dataset.tab, resultMessage: '' });
  },

  onToggleLights() {
    this.setData({ lightsOn: !this.data.lightsOn });
  },

  onSetAngle(e: any) {
    this.setData({ angle: e.currentTarget.dataset.angle });
  },

  onSelectPart(e: any) {
    const key = normalizeZone(e.currentTarget.dataset.key);
    if (!key) return;
    this.setData({
      selectedPartKey: key,
      activePart: PARTS_MAP[key],
      resultMessage: '',
    });
  },

  onToggleToItem(e: any) {
    const idx = Number(e.currentTarget.dataset.idx);
    const list = [...this.data.toList];
    list[idx].checked = !list[idx].checked;
    const rawSum = list.reduce((acc, item) => (item.checked ? acc + item.price : acc), 0);
    this.setData({ toList: list, toTotalText: formatMoney(Math.round(rawSum * 0.9)) });
  },

  onTogglePart(e: any) {
    const idx = Number(e.currentTarget.dataset.idx);
    const list = [...this.data.partsList];
    list[idx].checked = !list[idx].checked;
    const sum = list.reduce((acc, item) => (item.checked ? acc + item.price : acc), 0);
    this.setData({ partsList: list, partsTotalText: formatMoney(sum) });
  },

  async onBookNode() {
    const res = await syncCreatePartOrder({
      part_id: this.data.activePart.partId || 1,
      supplier_id: 1,
      quantity: 1,
      payment_method: 'BCC_CARD',
      delivery_address: `BCC Service: ${this.data.activePart.title}`,
    });

    this.setData({
      resultMessage: res
        ? `Оформлено по узлу «${this.data.activePart.title}» (${this.data.activePart.totalText}). Заказ #${res.part_order_id} в БД.`
        : `Оформлено по узлу «${this.data.activePart.title}» (${this.data.activePart.totalText}).`,
    });
  },

  async onConfirmTo() {
    const checkedItems = this.data.toList.filter((i) => i.checked);
    const firstPartId = checkedItems[0]?.partId || 4;

    const res = await syncCreatePartOrder({
      part_id: firstPartId,
      supplier_id: 1,
      quantity: Math.max(1, checkedItems.length),
      payment_method: 'BCC_CARD',
      delivery_address: `Заявка ТО (${this.data.carTitle})`,
    });

    this.setData({
      resultMessage: res
        ? `Выбор ТО (${this.data.toTotalText} ₸) оформлен. Чек #${res.part_order_id} сохранён в BCC.`
        : `Выбор ТО на сумму ${this.data.toTotalText} ₸ оформлен.`,
    });
  },

  async onOrderParts() {
    const checkedParts = this.data.partsList.filter((i) => i.checked);
    const firstPartId = checkedParts[0]?.partId || 5;
    const totalAmount = checkedParts.reduce((acc, item) => acc + item.price, 0);

    const orderRes = await syncCreatePartOrder({
      part_id: firstPartId,
      supplier_id: 1,
      quantity: Math.max(1, checkedParts.length),
      payment_method: 'BCC_INSTALLMENT_0_0_12',
      delivery_address: 'г. Алматы, ул. Панфилова 98',
    });

    await syncCreateCreditApplication({
      target_type: 'PART',
      car_id: this.data.carId,
      part_order_id: orderRes?.part_order_id,
      product_type: 'INSTALLMENT',
      total_amount: totalAmount,
      down_payment: 0,
      term_months: 12,
      interest_rate: 0,
    });

    this.setData({
      resultMessage: orderRes
        ? `Заказ запчастей #${orderRes.part_order_id} на ${this.data.partsTotalText} ₸ оформлен в рассрочку BCC 0-0-12.`
        : `Заказ запчастей на ${this.data.partsTotalText} ₸ оформлен в рассрочку BCC 0-0-12.`,
    });
  },

  onGoBack() {
    goBackScreen();
  },
});
