// Small wrapper around fetch() for the FoundIt REST API.
const TOKEN_KEY = 'foundit_token';

export const auth = {
  get token() { return localStorage.getItem(TOKEN_KEY); },
  set token(t) { if (t) localStorage.setItem(TOKEN_KEY, t); else localStorage.removeItem(TOKEN_KEY); },
};

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

function errorText(data, status) {
  if (data && typeof data.detail === 'string') return data.detail;
  if (data && Array.isArray(data.detail) && data.detail.length) {
    const m = data.detail[0].msg || 'Please check the form.';
    return m.replace(/^Value error, /, '');
  }
  return status >= 500 ? 'The server had a problem. Please try again.' : 'Something went wrong.';
}

export async function api(path, { method = 'GET', body, form } = {}) {
  const headers = {};
  if (auth.token) headers.Authorization = 'Bearer ' + auth.token;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body); }
  let res;
  try { res = await fetch('/api' + path, { method, headers, body: payload }); }
  catch (e) { throw new ApiError(0, 'No connection. Check your internet and try again.'); }
  let data = null;
  try { data = await res.json(); } catch (e) { /* empty body */ }
  if (!res.ok) throw new ApiError(res.status, errorText(data, res.status));
  return data;
}

export const get = path => api(path);
export const post = (path, body = {}) => api(path, { method: 'POST', body });
export const put = (path, body = {}) => api(path, { method: 'PUT', body });
export const del = path => api(path, { method: 'DELETE' });
