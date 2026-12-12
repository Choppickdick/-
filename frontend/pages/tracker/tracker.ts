import {
  syncGetOrder,
  syncPartnerWebhook,
  syncAddGarageCar,
} from '../../src/shared/api/bccApi';

declare const my: any;
declare const getApp: any;

interface RoutePoint {
  id: string;
  stage: number;
  name: string;
  badge: string;
  detail: string;
  eta: string;
  percent: number;
}

const DEFAULT_POINTS: RoutePoint[] = [
  { id: 's1', stage: 1, name: 'США / Корея', badge: 'Выкуп и порт', detail: 'Проверка CarFax · Погрузка в контейнер', eta: '45 дней', percent: 12 },
  { id: 's2', stage: 2, name: 'Грузия', badge: 'Транзит', detail: 'Терминал Поти · Таможенная очистка', eta: '28 дней', percent: 36 },
  { id: 's3', stage: 3, name: 'Чёрное море', badge: 'В пути', detail: 'Паромная и транзитная переправа', eta: '16 дней', percent: 60 },
  { id: 's4', stage: 4, name: 'Каспий / РК', badge: 'Таможня РК', detail: 'Порт Актау → Алматы · Оформление СБКТС', eta: '4 дня', percent: 82 },
  { id: 's5', stage: 5, name: 'Выдача РК', badge: 'Прибыл', detail: 'Авто в Алматы · Залог и полис оформлены', eta: 'Сегодня', percent: 100 },
];

function readActiveOrder(): any {
  try {
    const app = typeof getApp === 'function' ? getApp() : null;
    if (app && app.globalData && app.globalData.activeOrder) {
      return app.globalData.activeOrder;
    }
  } catch {}
  try {
    const res = my.getStorageSync({ key: 'bcc_active_order' });
    if (res && res.data) return res.data;
  } catch {}
  return null;
}

function writeActiveOrder(order: any) {
  try {
    const app = typeof getApp === 'function' ? getApp() : null;
    if (app) {
      app.globalData = app.globalData || {};
      app.globalData.activeOrder = order;
    }
  } catch {}
  try {
    my.setStorageSync({ key: 'bcc_active_order', data: order });
  } catch {}
}

function goHomeTab() {
  my.switchTab({
    url: '/pages/index/index',
    fail: () => {
      my.reLaunch({ url: '/pages/index/index' });
    },
  });
}

Page({
  data: {
    stepIndex: 0,
    carPercent: 12,
    points: DEFAULT_POINTS,
    currentPoint: DEFAULT_POINTS[0],
    partnerName: 'W8 Shipping',
    partnerCode: 'w8_shipping',
    trackingNumber: 'BCC-TRK-1001',
    containerBooking: 'CONT-W8-40HC',
    escrowSummary: 'Разморожено 30% · На эскроу 70%',
    order: {
      order_id: null,
      carId: 1,
      carTitle: 'Toyota Camry SE 2023',
      priceText: '13 800 000 ₸',
      payType: 'Эскроу-счёт BCC (поэтапная разморозка)',
    } as any,
  },

  _pollTimer: null as any,
  _isSyncing: false,
  _lastSyncedOrderId: null as number | null,

  async onLoad() {
    await this.syncFromServer(true);
    this.startPolling();
  },

  async onShow() {
    await this.syncFromServer(true);
    this.startPolling();
  },

  onHide() {
    this.stopPolling();
  },

  onUnload() {
    this.stopPolling();
  },

  startPolling() {
    this.stopPolling();
    this._pollTimer = setInterval(() => {
      this.syncFromServer(false);
    }, 3000);
  },

  stopPolling() {
    if (this._pollTimer) {
      clearInterval(this._pollTimer);
      this._pollTimer = null;
    }
  },

  applyServerTracker(apiData: any, savedLocal?: any) {
    if (!apiData || !apiData.order_id) return;

    const stage = Math.max(1, Math.min(5, Number(apiData.current_stage || 1)));
    const idx = stage - 1;
    const carInfo = apiData.car || {};
    const partnerInfo = apiData.partner || {};

    const mappedPoints: RoutePoint[] = Array.isArray(apiData.checkpoints) && apiData.checkpoints.length > 0
      ? apiData.checkpoints.map((cp: any, i: number) => ({
          id: `s${cp.step || i + 1}`,
          stage: cp.step || i + 1,
          name: (cp.label || '').replace(/^\d+\.\s*/, ''),
          badge: cp.done ? 'Пройдено API' : 'Ожидается',
          detail: cp.sub || DEFAULT_POINTS[i]?.detail || '',
          eta: cp.passed_at ? cp.passed_at.slice(0, 16) : (DEFAULT_POINTS[i]?.eta || ''),
          percent: DEFAULT_POINTS[i]?.percent ?? Math.round((i / 4) * 100),
        }))
      : DEFAULT_POINTS;

    const totalFormatted = Number(apiData.total_kzt || 0)
      .toString()
      .replace(/\B(?=(\d{3})+(?!\d))/g, ' ');

    const carTitle = carInfo.brand
      ? `${carInfo.brand} ${carInfo.model || ''} ${carInfo.year || ''}`.trim()
      : (savedLocal?.carTitle || this.data.order.carTitle);

    const orderState = {
      order_id: Number(apiData.order_id),
      carId: Number(carInfo.car_id || savedLocal?.carId || 1),
      partnerId: Number(partnerInfo.partner_id || savedLocal?.partnerId || 1),
      tracking_number: apiData.tracking_number || savedLocal?.tracking_number,
      carTitle,
      priceText: totalFormatted ? `${totalFormatted} ₸` : (savedLocal?.priceText || '13 800 000 ₸'),
      payType: savedLocal?.payType || `Партнёр: ${partnerInfo.name || 'W8 Shipping'} · Эскроу BCC`,
      stepIndex: stage,
    };

    this._lastSyncedOrderId = Number(apiData.order_id);
    writeActiveOrder(orderState);

    this.setData({
      order: orderState,
      stepIndex: idx,
      carPercent: Number(apiData.car_progress_pct ?? mappedPoints[idx].percent),
      points: mappedPoints,
      currentPoint: mappedPoints[idx],
      partnerName: partnerInfo.name || 'W8 Shipping',
      partnerCode: partnerInfo.code || 'w8_shipping',
      trackingNumber: apiData.tracking_number || `BCC-TRK-${apiData.order_id}`,
      containerBooking: apiData.container_booking || 'CONT-W8-40HC',
      escrowSummary: `Выплачено ${apiData.released_pct || 30}% · Заморожено на эскроу ${100 - (apiData.released_pct || 30)}%`,
    });
  },

  async syncFromServer(forceResetOnNewOrder = false) {
    if (this._isSyncing) return;
    this._isSyncing = true;

    try {
      const saved = readActiveOrder();
      const orderId = Number(saved?.order_id || 0);

      if (orderId <= 0) {
        return;
      }

      if (forceResetOnNewOrder && this._lastSyncedOrderId !== orderId) {
        this._lastSyncedOrderId = orderId;
        const initialStageIdx = Math.max(0, Math.min(4, Number(saved?.stepIndex || 1) - 1));
        this.setData({
          stepIndex: initialStageIdx,
          carPercent: DEFAULT_POINTS[initialStageIdx].percent,
          points: DEFAULT_POINTS,
          currentPoint: DEFAULT_POINTS[initialStageIdx],
          trackingNumber: saved?.tracking_number || `BCC-TRK-${orderId}`,
          order: {
            ...this.data.order,
            ...saved,
            order_id: orderId,
          },
        });
      }

      if (saved?.isLocalFallback) {
        return;
      }

      const fresh = await syncGetOrder(orderId);
      if (fresh && fresh.order_id) {
        this.applyServerTracker(fresh, saved);
      }
    } finally {
      this._isSyncing = false;
    }
  },

  onPickStep() {
    my.showToast({
      content: `Статус обновляется автоматически по API ${this.data.partnerName}`,
      duration: 1800,
    });
  },

  async onNextStep() {
    if (this._isSyncing) return;
    const currentStage = this.data.stepIndex + 1;
    if (currentStage >= 5) {
      my.showToast({ content: 'Автомобиль уже доставлен в Алматы', duration: 1500 });
      return;
    }

    this._isSyncing = true;
    try {
      const nextStage = currentStage + 1;
      const webhookRes = await syncPartnerWebhook(this.data.partnerCode, {
        vin_or_tracking: this.data.trackingNumber,
        new_stage: nextStage,
        container_booking: this.data.containerBooking,
      });

      if (webhookRes && webhookRes.tracker) {
        this.applyServerTracker(webhookRes.tracker, readActiveOrder());
      }
    } finally {
      this._isSyncing = false;
    }
  },

  async onAddArrivedToGarage() {
    const garageRes = my.getStorageSync({ key: 'bcc_garage_list' });
    const list = Array.isArray(garageRes?.data) ? [...garageRes.data] : [];
    const title = this.data.order?.carTitle || 'Toyota Camry SE 2023';
    const carId = Number(this.data.order?.carId || 1);

    const randomNum = Math.floor(100 + Math.random() * 899);
    const dynamicPlate = `${randomNum} BCC`;

    const createdCar = await syncAddGarageCar({
      model: title,
      custom_name: title,
      license_plate: `02 ${dynamicPlate}`,
      year: 2024,
      user_id: 1,
      car_id: carId,
    });

    const newCar = {
      id: `car_${Date.now()}`,
      garageId: createdCar ? Number(createdCar.garage_id || createdCar.id) : undefined,
      carId,
      shortName: title.split(' ')[0],
      model: title,
      plate: dynamicPlate,
      region: '02',
      year: '2024',
      engine: title.toLowerCase().includes('zeekr') ? 'Electro 4WD' : '2.5 AT',
      mileage: '0',
      hasInsurance: false,
    };

    list.push(newCar);
    my.setStorageSync({ key: 'bcc_garage_list', data: list });
    my.setStorageSync({ key: 'bcc_active_car', data: newCar });

    goHomeTab();
  },
});