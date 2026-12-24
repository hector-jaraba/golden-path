export const send = (payload: string) => fetch('/orders', {method: 'POST', body: payload});
