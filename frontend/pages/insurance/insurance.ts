import { syncCreateInsurance, syncUserInsurances } from '../../src/shared/api/bccApi';

declare const my: any;

Page({
  data: {
    carId: 1,
    carKey: 'default',
    carName: 'Hyundai Tucson · 777 ABC 02',
    plan: 'ogpo',
    exp: 'high',
    useBonus: true,
    finalPrice: 5950,
    finalPriceText: '5 950',
    issued: false,
    alreadyIssued: false,
    isSubmitting: false,
    policyNumber: '',
  },

  refreshActiveCarFromStorage() {
    let saved: any = null;
    try {
      const activeRes = my.getStorageSync({ key: 'bcc_active_car' });
      saved = activeRes && activeRes.data;
    } catch {}

    const carId = Number((saved && saved.carId) || this.data.carId || 1);
    const carKey = saved
      ? `${saved.id || carId}_${saved.plate || ''}_${saved.region || ''}`
      : `car_${carId}`;

    this.setData({
      carId,
      carKey,
      ...(saved ? { carName: `${saved.model} · ${saved.plate} ${saved.region}` } : {}),
    });
    return saved;
  },

  async onLoad(query: any) {
    const saved = this.refreshActiveCarFromStorage();
    if (query && query.carId) {
      this.setData({ carId: Number(query.carId) });
    }
    this.recalc();
    await this.syncFromServerAndCache(saved);
  },

  async onShow() {
    const saved = this.refreshActiveCarFromStorage();
    this.recalc();
    await this.syncFromServerAndCache(saved);
  },

  async syncFromServerAndCache(savedCar?: any) {
    this.syncPlanStatus();

    const saved = savedCar || this.refreshActiveCarFromStorage();
    const carTitleMarker = saved ? String(saved.model || '').trim() : '';
    const plateMarker = saved ? `${saved.plate || ''} ${saved.region || ''}`.trim() : '';
    if (!plateMarker || !carTitleMarker) return;

    const list = await syncUserInsurances(1);
    if (Array.isArray(list)) {
      let map: Record<string, string> = {};
      try {
        const policiesRes = my.getStorageSync({ key: 'bcc_issued_policies' });
        map = (policiesRes && policiesRes.data) || {};
      } catch {}

      list.forEach((ins: any) => {
        const info = String(ins.info_text || '');
        if (info.includes(plateMarker) && info.includes(carTitleMarker)) {
          const t = String(ins.insurance_type || '').toLowerCase();
          if (t.includes('огпо')) {
            map[`${this.data.carKey}_ogpo`] = ins.policy_number;
          }
          if (t.includes('каско')) {
            map[`${this.data.carKey}_kasko`] = ins.policy_number;
          }
        }
      });

      try {
        my.setStorageSync({ key: 'bcc_issued_policies', data: map });
      } catch {}
      this.syncPlanStatus();
    }
  },

  syncPlanStatus() {
    let map: Record<string, string> = {};
    try {
      const policiesRes = my.getStorageSync({ key: 'bcc_issued_policies' });
      map = (policiesRes && policiesRes.data) || {};
    } catch {}

    const lookupKey = `${this.data.carKey}_${this.data.plan}`;
    const existingPolicy = map[lookupKey];

    if (existingPolicy) {
      this.setData({
        issued: true,
        alreadyIssued: true,
        policyNumber: existingPolicy,
      });
    } else {
      this.setData({
        issued: false,
        alreadyIssued: false,
        policyNumber: '',
      });
    }
  },

  onPickPlan(e: any) {
    this.setData({ plan: e.currentTarget.dataset.plan }, () => {
      this.recalc();
      this.syncPlanStatus();
    });
  },

  onPickExp(e: any) {
    if (this.data.alreadyIssued) return;
    this.setData({ exp: e.currentTarget.dataset.exp }, () => this.recalc());
  },

  onToggleBonus() {
    if (this.data.alreadyIssued) return;
    this.setData({ useBonus: !this.data.useBonus }, () => this.recalc());
  },

  recalc() {
    const base = this.data.plan === 'ogpo' ? 18400 : 145000;
    const coeff = this.data.exp === 'low' ? 1.25 : this.data.exp === 'mid' ? 1.1 : 1.0;
    const raw = Math.round(base * coeff);
    const total = this.data.useBonus ? Math.max(0, raw - 12450) : raw;
    this.setData({
      finalPrice: total,
      finalPriceText: total.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' '),
    });
  },

  async onPayPolicy() {
    if (this.data.alreadyIssued || this.data.isSubmitting) {
      my.showToast({
        content: `Полис № ${this.data.policyNumber} уже активен для этого авто`,
        duration: 1800,
      });
      return;
    }

    this.setData({ isSubmitting: true });
    try {
      const planLabel = this.data.plan === 'ogpo' ? 'ОГПО ВТС' : 'КАСКО Полный';
      const res = await syncCreateInsurance({
        user_id: 1,
        car_id: this.data.carId || 1,
        insurance_type: planLabel,
        company_name: 'BCC Insurance',
        cost: this.data.finalPrice,
        info_text: `${planLabel} для ${this.data.carName}${this.data.useBonus ? ' (списано 12 450 бонусов BCC)' : ''}`,
      });

      const policyNum = (res && res.policy_number) || `BCC-INS-${Date.now().toString().slice(-5)}`;

      let map: Record<string, string> = {};
      try {
        const policiesRes = my.getStorageSync({ key: 'bcc_issued_policies' });
        map = (policiesRes && policiesRes.data) || {};
      } catch {}
      map[`${this.data.carKey}_${this.data.plan}`] = policyNum;
      try {
        my.setStorageSync({ key: 'bcc_issued_policies', data: map });
      } catch {}

      try {
        const activeRes = my.getStorageSync({ key: 'bcc_active_car' });
        const activeCar = activeRes && activeRes.data;
        if (activeCar) {
          activeCar.hasInsurance = true;
          my.setStorageSync({ key: 'bcc_active_car', data: activeCar });

          const listRes = my.getStorageSync({ key: 'bcc_insured_cars' });
          const insuredKeys: string[] = listRes && Array.isArray(listRes.data) ? listRes.data : [];
          const plateKey = `${activeCar.plate || ''}_${activeCar.region || ''}`;

          if (activeCar.id && !insuredKeys.includes(String(activeCar.id))) {
            insuredKeys.push(String(activeCar.id));
          }
          if (plateKey !== '_' && !insuredKeys.includes(plateKey)) {
            insuredKeys.push(plateKey);
          }
          my.setStorageSync({ key: 'bcc_insured_cars', data: insuredKeys });
        }
      } catch {}

      this.setData({
        issued: true,
        alreadyIssued: true,
        policyNumber: policyNum,
      });
    } finally {
      this.setData({ isSubmitting: false });
    }
  },

  onBackHome() {
    my.navigateBack({
      fail: () => {
        my.switchTab({
          url: '/pages/index/index',
          fail: () => {
            my.reLaunch({ url: '/pages/index/index' });
          },
        });
      },
    });
  },
});