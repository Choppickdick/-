import { saveLocal } from '../../src/shared/api/platform';
import {
  syncCars,
  syncCreateOrder,
  syncCreateCreditApplication,
} from '../../src/shared/api/bccApi';

interface CatalogCar {
  id: string;
  carId: number;
  partnerId: number;
  tag: string;
  badge: string;
  route: string;
  title: string;
  specs: string;
  price: number;
  priceText: string;
  monthlyText: string;
}

const FALLBACK_CATALOG: CatalogCar[] = [
  {
    id: 'm1',
    carId: 1,
    partnerId: 1,
    tag: 'usa',
    badge: 'ИЗ США · ЭСКРОУ BCC',
    route: 'США → Грузия → Чёрное море → Каспий',
    title: 'Toyota Camry SE 2023',
    specs: '2.5 AT · Пробег 14 200 км · Без ДТП',
    price: 12476500,
    priceText: '12 476 500 ₸',
    monthlyText: '198 000 ₸',
  },
  {
    id: 'm2',
    carId: 2,
    partnerId: 3,
    tag: 'leasing',
    badge: 'ЛИЗИНГ 0% · ВЫГОДА 28%',
    route: 'Корея → Грузия → Каспий',
    title: 'Hyundai Tucson Prime 2024',
    specs: '2.0 AT · Пробег 9 800 км · Гарантия',
    price: 12971500,
    priceText: '12 971 500 ₸',
    monthlyText: '206 000 ₸',
  },
  {
    id: 'm3',
    carId: 3,
    partnerId: 4,
    tag: 'stock',
    badge: 'MANHEIM · БЕЗ ДТП',
    route: 'США → Грузия → Чёрное море → Каспий',
    title: 'Kia K5 Luxe 2023',
    specs: '2.0 AT · Пробег 24 000 км · Manheim',
    price: 12130000,
    priceText: '12 130 000 ₸',
    monthlyText: '192 000 ₸',
  },
  {
    id: 'm4',
    carId: 4,
    partnerId: 5,
    tag: 'usa',
    badge: 'ЭЛЕКТРО · ЛЬГОТНЫЙ КРЕДИТ',
    route: 'Китай / США → Каспий → Алматы',
    title: 'Zeekr 001 Long Range 2024',
    specs: 'Electro 4WD · Пробег 1 200 км',
    price: 16931500,
    priceText: '16 931 500 ₸',
    monthlyText: '269 000 ₸',
  },
];

function goTrackerScreen() {
  my.switchTab({
    url: '/pages/tracker/tracker',
    fail: () => {
      my.navigateTo({
        url: '/pages/tracker/tracker',
        fail: () => {
          my.reLaunch({ url: '/pages/tracker/tracker' });
        },
      });
    },
  });
}

Page({
  data: {
    allCars: FALLBACK_CATALOG,
    activeTag: 'all',
    visibleCars: FALLBACK_CATALOG,
    showPayModal: false,
    selectedCar: FALLBACK_CATALOG[0],
    payType: 'credit',
    termMonths: 60,
    calculatedMonthly: '198 000',
  },

  async onLoad(query: any) {
    if (query && query.filter) {
      this.applyFilter(query.filter);
    }

    const serverCars = await syncCars();
    if (Array.isArray(serverCars) && serverCars.length > 0) {
      const mapped: CatalogCar[] = serverCars.map((c: any) => {
        const price = Number(c.pricing?.total_kzt || c.bcc_price_kzt || 12476500);
        const monthly = Math.round((price * 0.85 * 1.12) / 60);
        return {
          id: `db_${c.car_id}`,
          carId: Number(c.car_id),
          partnerId: Number(c.partner_id || 1),
          tag: c.tag || 'usa',
          badge: c.partner_name ? `${c.partner_name.toUpperCase()} · ЭСКРОУ BCC` : 'ИЗ США · ЭСКРОУ BCC',
          route: c.route_label || 'США → Грузия → Чёрное море → Каспий',
          title: `${c.brand} ${c.model} ${c.year}`,
          specs: `${c.transmission || 'АКПП'} · Пробег ${Number(c.mileage || 0).toLocaleString('ru-RU')} км`,
          price,
          priceText: `${price.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} ₸`,
          monthlyText: `${monthly.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} ₸`,
        };
      });

      this.setData({ allCars: mapped }, () => {
        this.applyFilter(this.data.activeTag);
      });
    }
  },

  onFilter(e: any) {
    this.applyFilter(e.currentTarget.dataset.tag);
  },

  applyFilter(tag: string) {
    const source = this.data.allCars || FALLBACK_CATALOG;
    const list = tag === 'all' ? source : source.filter((c: CatalogCar) => c.tag === tag);
    this.setData({ activeTag: tag, visibleCars: list });
  },

  onOpenPayModal(e: any) {
    const { car, id, pay } = e.currentTarget.dataset;
    const foundCar =
      (car && car.carId ? car : null) ||
      this.data.visibleCars.find((c: CatalogCar) => c.id === id) ||
      this.data.selectedCar;

    this.setData(
      {
        showPayModal: true,
        selectedCar: foundCar,
        payType: pay || 'credit',
        termMonths: 60,
      },
      () => this.recalc()
    );
  },

  onClosePayModal() {
    this.setData({ showPayModal: false });
  },

  onNoop() {},

  onSetPayType(e: any) {
    this.setData({ payType: e.currentTarget.dataset.pay }, () => this.recalc());
  },

  onSetTerm(e: any) {
    this.setData({ termMonths: Number(e.currentTarget.dataset.m) }, () => this.recalc());
  },

  recalc() {
    const principal = this.data.selectedCar.price * 0.85;
    const monthly = Math.round((principal * 1.12) / this.data.termMonths);
    const formatted = monthly.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    this.setData({ calculatedMonthly: formatted });
  },

  async onConfirmPurchase() {
    const { selectedCar, payType, calculatedMonthly, termMonths } = this.data;
    const carId = Number(selectedCar.carId || 1);
    const partnerId = Number(selectedCar.partnerId || 1);

    const orderRes: any = await syncCreateOrder(carId, 1);

    if (payType === 'credit') {
      await syncCreateCreditApplication({
        user_id: 1,
        target_type: 'CAR',
        car_id: carId,
        product_type: 'LEASING',
        total_amount: selectedCar.price,
        down_payment: Math.round(selectedCar.price * 0.15),
        term_months: termMonths,
        interest_rate: 12.0,
      });
    }

    const serverOrderId = Number(orderRes?.order_id || orderRes?.id || 0);
    const freshOrder = {
      order_id: serverOrderId || Date.now(),
      isLocalFallback: serverOrderId <= 0,
      carId,
      partnerId,
      tracking_number: orderRes?.tracking_number || `BCC-TRK-${1000 + carId}`,
      carTitle: selectedCar.title,
      priceText: selectedCar.priceText,
      payType:
        payType === 'credit'
          ? `Автокредит / Лизинг (${calculatedMonthly} ₸/мес на ${termMonths} мес)`
          : 'Оплата со счёта BCC (Эскроу-защита)',
      stepIndex: 1,
    };

    saveLocal('bcc_active_order', freshOrder);

    this.setData({
      showPayModal: false,
    });

    try {
      const app = (typeof getApp === 'function' ? getApp() : null) as any;
      if (app) {
        app.globalData = app.globalData || {};
        app.globalData.activeOrder = freshOrder;
      }
      my.setStorageSync({ key: 'bcc_active_order', data: freshOrder });
    } catch {}
    goTrackerScreen();
  },
});