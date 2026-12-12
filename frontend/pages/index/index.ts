import {
  syncGarage,
  syncAddGarageCar,
  syncDeleteGarageCar,
  syncGetFines,
  syncPayFines,
} from '../../src/shared/api/bccApi';

interface CarItem {
  id: string;
  garageId?: number;
  carId: number;
  shortName: string;
  model: string;
  plate: string;
  region: string;
  year: string;
  engine: string;
  mileage: string;
  hasInsurance?: boolean;
}

interface PresetItem {
  id: string;
  carId: number;
  name: string;
  year: string;
  engine: string;
  mileage: string;
}

const PRESETS: PresetItem[] = [
  { id: 'p1', carId: 2, name: 'Hyundai Tucson', year: '2023', engine: '2.0 AT', mileage: '9 800' },
  { id: 'p2', carId: 1, name: 'Toyota Camry 75', year: '2023', engine: '2.5 AT', mileage: '14 200' },
  { id: 'p3', carId: 1, name: 'Kia K5', year: '2022', engine: '2.0 AT', mileage: '51 200' },
  { id: 'p4', carId: 2, name: 'Li Auto L7', year: '2024', engine: '1.5 Hybrid', mileage: '11 500' },
  { id: 'p5', carId: 2, name: 'Zeekr 001', year: '2024', engine: 'Electro 4WD', mileage: '9 200' },
  { id: 'p6', carId: 2, name: 'Hyundai Elantra', year: '2023', engine: '1.6 AT', mileage: '28 100' },
  { id: 'p7', carId: 1, name: 'Toyota RAV4', year: '2022', engine: '2.0 CVT', mileage: '39 400' },
];

function getStorageArray(key: string): any[] {
  const res = my.getStorageSync({ key });
  return res && Array.isArray(res.data) ? res.data : [];
}

function checkCarInsurance(car: Partial<CarItem>, insuredKeys: string[], savedActive: any): boolean {
  const idKey = car.id ? String(car.id) : '';
  const plateKey = `${car.plate || ''}_${car.region || ''}`;

  if (idKey && insuredKeys.includes(idKey)) return true;
  if (plateKey !== '_' && insuredKeys.includes(plateKey)) return true;

  if (
    savedActive &&
    savedActive.hasInsurance &&
    ((idKey && String(savedActive.id) === idKey) ||
      (savedActive.plate === car.plate && savedActive.region === car.region))
  ) {
    return true;
  }

  return Boolean(car.hasInsurance);
}

function go(url: string) {
  const target = url.startsWith('/') ? url : `/${url}`;
  my.navigateTo({
    url: target,
    fail: () => {
      const pathOnly = target.split('?')[0];
      my.switchTab({
        url: pathOnly,
        fail: () => {
          my.reLaunch({ url: target });
        },
      });
    },
  });
}

Page({
  data: {
    hasCars: false,
    cars: [] as CarItem[],
    activeCarIndex: 0,
    activeCar: {
      id: 'default',
      carId: 1,
      shortName: 'Hyundai',
      model: 'Hyundai Tucson',
      plate: '777 ABC',
      region: '02',
      year: '2023',
      engine: '2.0 AT',
      mileage: '9 800',
      hasInsurance: false,
    } as CarItem,

    bonusBalance: '12 450',
    noticeText: '',
    finesCount: 0,
    finesAmountText: '0 ₸',

    showModal: false,
    modalMode: 'add',
    quickPresets: PRESETS.slice(0, 5),
    suggestions: [] as PresetItem[],

    inputModel: '',
    inputPlate: '',
    inputRegion: '02',
    autoYear: '',
    autoEngine: '',
    autoMileage: '',
    selectedCarId: 1,
  },

  async onLoad() {
    await this.loadGarageFromBackend();
  },

  async onShow() {
    await this.loadGarageFromBackend();
  },

  async loadGarageFromBackend() {
    const insuredKeys: string[] = getStorageArray('bcc_insured_cars');
    const activeRes = my.getStorageSync({ key: 'bcc_active_car' });
    const savedActive = activeRes ? activeRes.data : null;

    const localCars: CarItem[] = getStorageArray('bcc_garage_list');
    if (localCars.length > 0) {
      const idx = Math.min(this.data.activeCarIndex, localCars.length - 1);
      this.setData({
        hasCars: true,
        cars: localCars,
        activeCarIndex: idx,
        activeCar: localCars[idx],
      });
    }

    const rawRes: any = await syncGarage(1);
    const dbList = Array.isArray(rawRes)
      ? rawRes
      : Array.isArray(rawRes?.items)
      ? rawRes.items
      : Array.isArray(rawRes?.data)
      ? rawRes.data
      : null;

    if (Array.isArray(dbList)) {
      const mapped: CarItem[] = dbList.map((g: any) => {
        const rawGarageId = Number(g.garage_id || g.id || 0);
        const itemId = `db_${rawGarageId || g.car_id}`;
        const rawPlate = String(g.license_plate || '02 777 BCC').trim();
        const parts = rawPlate.split(' ');
        const hasRegion = parts.length > 1 && /^\d{2}$/.test(parts[0]);
        const region = hasRegion ? parts[0] : '02';
        const plate = hasRegion ? parts.slice(1).join(' ') : rawPlate;
        const fullName =
          g.custom_name || `${g.brand || ''} ${g.model || ''}`.trim() || 'Авто BCC';

        return {
          id: itemId,
          garageId: rawGarageId,
          carId: Number(g.car_id || 1),
          shortName: fullName.split(' ')[0],
          model: fullName,
          plate,
          region,
          year: String(g.year || '2023'),
          engine: '2.5 AT',
          mileage: '14 200',
          hasInsurance: checkCarInsurance({ id: itemId, plate, region }, insuredKeys, savedActive),
        };
      });

      if (mapped.length > 0) {
        const idx = Math.min(this.data.activeCarIndex, mapped.length - 1);
        const active = mapped[idx];
        my.setStorageSync({ key: 'bcc_garage_list', data: mapped });
        my.setStorageSync({ key: 'bcc_active_car', data: active });
        my.setStorageSync({ key: 'selectedCarId', data: active.carId || 1 });
        this.setData({
          hasCars: true,
          cars: mapped,
          activeCarIndex: idx,
          activeCar: active,
        });
      }
    }

    await this.refreshActiveCarFines();
  },

  persistCars(cars: CarItem[], activeIndex: number) {
    const hasCars = cars.length > 0;
    const safeIndex = hasCars ? Math.max(0, Math.min(activeIndex, cars.length - 1)) : 0;
    const active = hasCars ? cars[safeIndex] : this.data.activeCar;

    this.setData({
      hasCars,
      cars,
      activeCarIndex: safeIndex,
      activeCar: active,
    });

    my.setStorageSync({ key: 'bcc_garage_list', data: cars });

    if (hasCars && active) {
      my.setStorageSync({ key: 'bcc_active_car', data: active });
      my.setStorageSync({ key: 'selectedCarId', data: active.carId || 1 });
    } else {
      my.setStorageSync({ key: 'bcc_active_car', data: null });
    }
  },

  async onSelectCar(e: any) {
    const idx = Number(e.currentTarget.dataset.idx);
    const car = this.data.cars[idx];
    if (!car) return;
    this.persistCars(this.data.cars, idx);
    await this.refreshActiveCarFines();
  },

  onDeleteCar() {
    const list = [...this.data.cars];
    const idx = this.data.activeCarIndex;
    const target = list[idx];
    if (!target) return;

    (my as any).confirm({
      title: 'Удалить автомобиль?',
      content: `${target.model} (${target.plate} ${target.region}) будет удалён из гаража.`,
      confirmButtonText: 'Удалить',
      cancelButtonText: 'Отмена',
      success: async (res: any) => {
        if (!res || !res.confirm) return;

        if (target.garageId && target.garageId > 0) {
          await syncDeleteGarageCar(target.garageId, 1);
        }

        const deletedIds = getStorageArray('bcc_deleted_garage_ids');
        if (!deletedIds.includes(String(target.id))) {
          deletedIds.push(String(target.id));
          my.setStorageSync({ key: 'bcc_deleted_garage_ids', data: deletedIds });
        }

        list.splice(idx, 1);
        const nextIndex = Math.max(0, Math.min(idx, list.length - 1));
        this.persistCars(list, nextIndex);
        this.setData({
          noticeText: `Автомобиль ${target.model} (${target.plate} ${target.region}) удалён.`,
        });
      },
    });
  },

  onOpenAddModal() {
    this.setData({
      showModal: true,
      modalMode: 'add',
      inputModel: '',
      inputPlate: '',
      inputRegion: '02',
      autoYear: '',
      autoEngine: '',
      autoMileage: '',
      selectedCarId: 1,
      suggestions: [],
    });
  },

  onOpenReplaceModal() {
    const cur = this.data.activeCar;
    this.setData({
      showModal: true,
      modalMode: 'replace',
      inputModel: cur.model,
      inputPlate: cur.plate,
      inputRegion: cur.region,
      autoYear: cur.year,
      autoEngine: cur.engine,
      autoMileage: cur.mileage,
      selectedCarId: cur.carId || 1,
      suggestions: [],
    });
  },

  onCloseModal() {
    this.setData({ showModal: false });
  },

  onNoop() {},

  onModelInput(e: any) {
    const val: string = e.detail.value || '';
    const q = val.trim().toLowerCase();
    if (!q) {
      this.setData({
        inputModel: val,
        suggestions: [],
        autoYear: '',
        autoEngine: '',
        autoMileage: '',
      });
      return;
    }

    const matches = PRESETS.filter((p) => p.name.toLowerCase().includes(q)).slice(0, 4);
    const exact = matches.find((p) => p.name.toLowerCase() === q);

    this.setData({
      inputModel: val,
      suggestions: matches,
      autoYear: exact ? exact.year : this.data.autoYear,
      autoEngine: exact ? exact.engine : this.data.autoEngine,
      autoMileage: exact ? exact.mileage : this.data.autoMileage,
      selectedCarId: exact ? exact.carId : this.data.selectedCarId,
    });
  },

  onPickPreset(e: any) {
    const item: PresetItem = e.currentTarget.dataset.item;
    this.setData({
      inputModel: item.name,
      autoYear: item.year,
      autoEngine: item.engine,
      autoMileage: item.mileage,
      selectedCarId: item.carId,
      suggestions: [],
    });
  },

  onPlateInput(e: any) {
    const raw = (e.detail.value || '').toUpperCase().replace(/[^0-9A-Z]/g, '');
    const formatted = raw.length > 3 ? `${raw.slice(0, 3)} ${raw.slice(3, 6)}` : raw;
    this.setData({ inputPlate: formatted });
  },

  onRegionInput(e: any) {
    this.setData({ inputRegion: e.detail.value || '02' });
  },

  async onSaveCar() {
    const model = this.data.inputModel.trim() || 'Hyundai Tucson';
    const shortName = model.split(' ')[0];
    const plate = this.data.inputPlate.trim() || '777 ABC';
    const region = this.data.inputRegion.trim() || '02';
    const year = this.data.autoYear || '2023';
    const engine = this.data.autoEngine || '2.0 AT';
    const mileage = this.data.autoMileage || '14 200';
    const carId = this.data.selectedCarId || 1;

    const created = await syncAddGarageCar({
      model,
      custom_name: model,
      license_plate: `${region} ${plate}`,
      year: Number(year) || 2023,
      user_id: 1,
    });

    const newGarageId = created ? Number(created.garage_id || created.id || 0) : 0;
    const list = [...this.data.cars];
    let targetIndex = 0;

    if (this.data.modalMode === 'replace' && list.length > 0) {
      targetIndex = this.data.activeCarIndex;
      list[targetIndex] = {
        ...list[targetIndex],
        carId,
        shortName,
        model,
        plate,
        region,
        year,
        engine,
        mileage,
      };
    } else {
      const newCar: CarItem = {
        id: newGarageId > 0 ? `db_${newGarageId}` : `car_${Date.now()}`,
        garageId: newGarageId || undefined,
        carId,
        shortName,
        model,
        plate,
        region,
        year,
        engine,
        mileage,
        hasInsurance: false,
      };
      list.unshift(newCar);
      targetIndex = 0;
    }

    this.persistCars(list, targetIndex);
    this.setData({
      showModal: false,
      noticeText:
        this.data.modalMode === 'replace'
          ? `Автомобиль заменён на ${model} (${plate} ${region}).`
          : `${model} (${plate} ${region}) добавлен в Мой гараж и синхронизирован с БД.`,
    });
    await this.refreshActiveCarFines();
  },

  onToggleBonusToast() {
    this.setData({
      noticeText: 'Бонусы BCC (12 450 ₸): можно списать при оплате страховки ОГПО/КАСКО или ТО.',
    });
  },

  async refreshActiveCarFines() {
    const cur = this.data.activeCar;
    if (!cur || !cur.plate) return null;
    const fullPlate = `${cur.plate} ${cur.region || '02'}`.trim();
    const res = await syncGetFines(fullPlate);
    const count = Number(res?.unpaid_count || 0);
    const total = Number(res?.total_due_kzt || 0);
    const formatted = `${total.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} ₸`;

    this.setData({
      finesCount: count,
      finesAmountText: formatted,
    });
    return res;
  },

  async onCheckFines() {
    const cur = this.data.activeCar;
    const fullPlate = `${cur.plate} ${cur.region || '02'}`.trim();
    const res = await this.refreshActiveCarFines();
    const count = Number(res?.unpaid_count || 0);
    const total = Number(res?.total_due_kzt || 0);

    if (count === 0) {
      this.setData({
        noticeText: `Проверка ${fullPlate} по базе МВД РК (ЕРАП): штрафов 0 ₸.`,
      });
      return;
    }

    const firstFine = res.items[0];
    const formatted = `${total.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} ₸`;
    this.setData({
      noticeText: `Обнаружен штраф (${count} шт.) на ${formatted}: ${firstFine.violation_title}.`,
    });

    (my as any).confirm({
      title: `Штраф МВД РК: ${formatted}`,
      content: `${firstFine.violation_title}\nКамера: ${firstFine.camera_location}\nОплатить со скидкой 50% со счёта BCC?`,
      confirmButtonText: 'Оплатить',
      cancelButtonText: 'Позже',
      success: async (dlg: any) => {
        if (!dlg || !dlg.confirm) return;
        const paidRes = await syncPayFines(fullPlate, 1);
        if (paidRes && paidRes.status === 'PAID') {
          this.setData({
            finesCount: 0,
            finesAmountText: '0 ₸',
            noticeText: `Штраф на ${formatted} оплачен со счёта BCC. Квитанция передана в ЕРАП МВД РК.`,
          });
        }
      },
    });
  },

  onCloseNotice() {
    this.setData({ noticeText: '' });
  },

  goCar3DModel() {
    const carId = this.data.activeCar?.carId || 1;
    go(`/pages/car3d/car3d?carId=${carId}&tab=3d`);
  },
  goCar3DTo() {
    const carId = this.data.activeCar?.carId || 1;
    go(`/pages/car3d/car3d?carId=${carId}&tab=to`);
  },
  goCar3DParts() {
    const carId = this.data.activeCar?.carId || 1;
    go(`/pages/car3d/car3d?carId=${carId}&tab=parts`);
  },
  goCatalogAll() {
    go('/pages/catalog/catalog?filter=all');
  },
  goCatalogLeasing() {
    go('/pages/catalog/catalog?filter=leasing');
  },
  goInsurance() {
    const carId = this.data.activeCar?.carId || 1;
    go(`/pages/insurance/insurance?carId=${carId}`);
  },
  goTracker() {
    go('/pages/tracker/tracker');
  },
});