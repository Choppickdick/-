import { saveLocal, loadLocal } from './platform';

// ⚠️ Вставь сюда свежий URL из окна cloudflared (без слэша на конце)
export const API_BASE = 'https://connecticut-offering-warranty-davis.trycloudflare.com';
const DEFAULT_USER_ID = 1;

declare const my: any;

function requestJson<T = any>(
  path: string,
  method: 'GET' | 'POST' | 'DELETE' = 'GET',
  data?: any,
): Promise<T> {
  return new Promise((resolve, reject) => {
    const url = `${API_BASE}${path}`;
    console.log(`[BCC-API] --> ${method} ${url}`, data || '');

    if (typeof my !== 'undefined' && typeof my.request === 'function') {
      my.request({
        url,
        method: method as any,
        data: data ? JSON.stringify(data) : undefined,
        headers: {
          'Content-Type': 'application/json',
        },
        timeout: 15000,
        success: (res: any) => {
          console.log(`[BCC-API] <-- ${res.status} ${url}`, res.data);
          if (res && res.status >= 200 && res.status < 300) {
            resolve(res.data as T);
          } else {
            reject(new Error(`HTTP ${res && res.status}`));
          }
        },
        fail: (err: any) => {
          console.error(`[BCC-API] FAIL ${url}`, err);
          reject(err);
        },
      });
      return;
    }

    reject(new Error('my.request недоступен в этом окружении'));
  });
}

export async function syncCars() {
  try {
    const cars = await requestJson<any[]>('/api/cars');
    saveLocal('bcc_api_cars', cars);
    return cars;
  } catch {
    return loadLocal('bcc_api_cars') || [];
  }
}

export async function syncCarParts(carId: number) {
  try {
    const parts = await requestJson<any[]>(`/api/cars/${carId}/parts`);
    saveLocal(`bcc_api_parts_${carId}`, parts);
    return parts;
  } catch {
    return loadLocal(`bcc_api_parts_${carId}`) || [];
  }
}

export async function syncCreateOrder(carId: number, userId = DEFAULT_USER_ID) {
  try {
    const tracker = await requestJson<any>('/api/orders', 'POST', { user_id: userId, car_id: carId });
    saveLocal('bcc_api_active_order', tracker);
    return tracker;
  } catch {
    return null;
  }
}

export async function syncAdvanceOrder(orderId: number) {
  try {
    const tracker = await requestJson<any>(`/api/orders/${orderId}/next`, 'POST');
    saveLocal('bcc_api_active_order', tracker);
    return tracker;
  } catch {
    return null;
  }
}

export async function syncGarage(userId = DEFAULT_USER_ID) {
  try {
    const list = await requestJson<any[]>(`/api/users/${userId}/garage`);
    saveLocal('bcc_api_garage', list);
    return list;
  } catch {
    return loadLocal('bcc_api_garage') || [];
  }
}

export async function syncAddGarageCar(payload: {
  model: string;
  license_plate: string;
  custom_name?: string;
  year?: number;
  user_id?: number;
  car_id?: number;
}) {
  try {
    return await requestJson<any>(
      `/api/users/${payload.user_id || DEFAULT_USER_ID}/garage`,
      'POST',
      payload
    );
  } catch {
    return null;
  }
}

export async function syncCreateInsurance(payload: {
  car_id: number;
  insurance_type: string;
  company_name?: string;
  cost: number;
  info_text?: string;
  user_id?: number;
}) {
  try {
    return await requestJson<any>('/api/insurances', 'POST', {
      user_id: DEFAULT_USER_ID,
      ...payload,
    });
  } catch {
    return null;
  }
}

export const autoApi = {
  getCars: syncCars,
  getCarParts: syncCarParts,
  createOrder: (userId: number, carId: number) => syncCreateOrder(carId, userId),
  advanceOrder: syncAdvanceOrder,
  getGarage: syncGarage,
  addGarageCar: syncAddGarageCar,
  createInsurance: syncCreateInsurance,
}

export async function syncCreatePartOrder(payload: {
  part_id: number;
  supplier_id?: number;
  quantity?: number;
  payment_method?: string;
  delivery_address?: string;
  user_id?: number;
}) {
  try {
    return await requestJson<any>('/api/part-orders', 'POST', {
      user_id: DEFAULT_USER_ID,
      supplier_id: 1,
      quantity: 1,
      payment_method: 'BCC_CARD',
      ...payload,
    });
  } catch {
    return null;
  }
}

export async function syncCreateCreditApplication(payload: {
  target_type?: string;
  car_id?: number;
  part_order_id?: number;
  product_type?: string;
  total_amount: number;
  down_payment?: number;
  term_months?: number;
  interest_rate?: number;
  user_id?: number;
}) {
  try {
    return await requestJson<any>('/api/credit-applications', 'POST', {
      user_id: DEFAULT_USER_ID,
      target_type: 'CAR',
      product_type: 'LEASING',
      down_payment: 0,
      term_months: 36,
      interest_rate: 12.5,
      ...payload,
    });
  } catch {
    return null;
  }
};

export async function syncDeleteGarageCar(garageId: number, userId = DEFAULT_USER_ID) {
  try {
    return await requestJson<any>(`/api/users/${userId}/garage/${garageId}`, 'DELETE');
  } catch {
    return null;
  }
}

export async function syncGetOrder(orderId: number) {
  try {
    return await requestJson<any>(`/api/orders/${orderId}`, 'GET');
  } catch {
    return null;
  }
}

export async function syncPartnerWebhook(
  partnerCode: string,
  payload: {
    vin_or_tracking: string;
    new_stage: number;
    container_booking?: string;
    comment?: string;
  }
) {
  try {
    return await requestJson<any>(
      `/api/webhooks/partners/${partnerCode}/tracking`,
      'POST',
      payload
    );
  } catch {
    return null;
  }
}

export async function syncUserInsurances(userId = DEFAULT_USER_ID) {
  try {
    return await requestJson<any[]>(`/api/users/${userId}/insurances`, 'GET');
  } catch {
    return [];
  }
}

export async function syncGetFines(licensePlate: string) {
  try {
    const q = encodeURIComponent(licensePlate);
    return await requestJson<any>(`/api/fines?license_plate=${q}`, 'GET');
  } catch {
    return { unpaid_count: 0, total_due_kzt: 0, items: [] };
  }
}

export async function syncPayFines(licensePlate: string, userId = DEFAULT_USER_ID) {
  try {
    const q = encodeURIComponent(licensePlate);
    return await requestJson<any>(`/api/fines/pay?license_plate=${q}&user_id=${userId}`, 'POST');
  } catch {
    return null;
  }
}