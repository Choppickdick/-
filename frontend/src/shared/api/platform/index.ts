import { getSdk, platformSdk } from './sdk';

export { default as identityBridge } from './identity';
export { default as paymentBridge } from './payment';
export { default as geoBridge } from './geo';
export { default as notificationsBridge } from './notifications';
export { default as filesBridge } from './files';
export { default as actionsBridge } from './actions';
export { readScenarios, setScenario, resetScenarios } from './bridgeScenarios';
export { platformSdk, getSdk, hasSdk, inIde, SdkTimeoutError, sdkError, SDK_CANCELLED } from './sdk';
export type { SandboxUser, SandboxPayment } from './sdk';
export type {
  IPlatformIdentity,
  IIdentityBridge,
  PaymentHold,
  IPaymentHoldRequest,
  IPaymentBridge,
  GeoResult,
  IGeoBridge,
  INotificationsBridge,
  IMapPoint,
  IFilesBridge,
  IActionsBridge
} from './types';
export type { PaymentScenario, GeoScenario } from './bridgeScenarios';

const TAB_PAGES = ['/pages/index/index'];

function resolveSdk(): any {
  try {
    if (typeof getSdk === 'function') {
      const s = getSdk();
      if (s) return s;
    }
  } catch (e) {}

  if (platformSdk) return platformSdk;

  // @ts-ignore
  if (typeof my !== 'undefined') {
    // @ts-ignore
    return my;
  }
  return (globalThis as any).my || null;
}

export function openScreen(url: string) {
  const sdk = resolveSdk();
  if (!sdk) return;

  const cleanPath = url.split('?')[0];
  if (TAB_PAGES.includes(cleanPath) && typeof sdk.switchTab === 'function') {
    sdk.switchTab({ url: cleanPath });
    return;
  }

  if (typeof sdk.navigateTo === 'function') {
    sdk.navigateTo({
      url,
      fail: (err: any) => {
        if (typeof sdk.alert === 'function') {
          sdk.alert({
            title: 'Не удалось открыть экран',
            content: `${url}: ${JSON.stringify(err)}`,
          });
        }
      },
    });
  }
}

export function goBackScreen() {
  const sdk = resolveSdk();
  if (sdk && typeof sdk.navigateBack === 'function') {
    sdk.navigateBack({
      fail: () => openScreen('/pages/index/index'),
    });
  }
}

export function saveLocal(key: string, data: any) {
  const sdk = resolveSdk();
  if (sdk && typeof sdk.setStorageSync === 'function') {
    sdk.setStorageSync({ key, data });
  }
}

export function loadLocal(key: string): any {
  const sdk = resolveSdk();
  if (sdk && typeof sdk.getStorageSync === 'function') {
    const res = sdk.getStorageSync({ key });
    return res ? res.data : null;
  }
  return null;
}
