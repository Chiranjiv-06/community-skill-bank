/**
 * Runtime Fallback Policy Helper
 *
 * Ensures production builds (import.meta.env.PROD) and live online authenticated
 * sessions never silently substitute mock/dev fixtures for failed API responses.
 */

export const isProductionRuntime = () => {
  try {
    return Boolean(typeof import.meta !== 'undefined' && import.meta.env && import.meta.env.PROD);
  } catch {
    return false;
  }
};

export const isNodeTestRuntime = () => {
  try {
    return typeof window === 'undefined' && typeof process !== 'undefined';
  } catch {
    return false;
  }
};

/**
 * Determine whether a local/mock fallback is permitted.
 * - Always disallowed in production builds unless explicitly offline.
 * - Disallowed in browser when authenticated with a live token and online.
 * - Permitted in Node test runners or unauthenticated offline dev sessions.
 */
export const shouldAllowMockFallback = ({ hasToken = false, isOnline = true } = {}) => {
  if (isProductionRuntime()) {
    return false;
  }
  if (isNodeTestRuntime()) {
    return process.env?.NODE_ENV === 'test' || !hasToken;
  }
  if (hasToken && isOnline) {
    return false;
  }
  return true;
};

export default shouldAllowMockFallback;
