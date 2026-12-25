export const CATALOG_CHANGED = 'studyonline:catalog-changed';

export async function signalCatalogChange(request) {
  const result = await request;
  if (result.ok) window.dispatchEvent(new Event(CATALOG_CHANGED));
  return result;
}
