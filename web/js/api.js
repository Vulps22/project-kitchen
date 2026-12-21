async function request(method, path, body) {
  const form = body instanceof FormData;
  const res = await fetch(path, {
    method,
    headers: body && !form ? { "content-type": "application/json" } : {},
    body: form ? body : body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.error ?? `${method} ${path} failed (${res.status})`);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  changes: (since) => request("GET", since ? `api/changes?since=${encodeURIComponent(since)}` : "api/changes"),
  today: () => request("GET", "api/today"),
  plan: () => request("GET", "api/plan"),
  planWeek: () => request("POST", "api/plan"),
  skipMeal: (id) => request("POST", `api/plan/meals/${id}/skip`),
  swapMeal: (id) => request("POST", `api/plan/meals/${id}/swap`),
  pickMeal: (id, recipeId) => request("POST", `api/plan/meals/${id}/pick`, { recipe_id: recipeId }),
  carousel: () => request("GET", "api/carousel"),
  craving: (recipeId, on) => request("PUT", `api/recipes/${recipeId}/craving`, { on }),
  opinion: (recipeId, opinion) => request("PUT", `api/recipes/${recipeId}/opinion`, { opinion }),
  warnings: () => request("GET", "api/warnings"),
  recipes: () => request("GET", "api/recipes"),
  eaten: (recipeId) => request("POST", "api/today/eaten", { recipe_id: recipeId }),
  choose: (recipeId) => request("POST", "api/today/choose", { recipe_id: recipeId }),
  removeStock: (id) => request("DELETE", `api/stock/${id}`),
  opened: (id) => request("POST", `api/stock/${id}/opened`),
  ingredients: () => request("GET", "api/ingredients"),
  recipe: (id) => request("GET", `api/recipes/${id}`),
  shop: (recipeId) => request("POST", "api/shopping", { recipe_id: recipeId }),
  ingredientNames: () => request("GET", "api/ingredient-names"),
  startScan: (files) => {
    const form = new FormData();
    for (const file of files) form.append("image", file, file.name);
    return request("POST", "api/scans", form);
  },
  scan: (id) => request("GET", `api/scans/${id}`),
  discardScan: (id) => request("DELETE", `api/scans/${id}`),
  confirmScan: (id, draft, keepImage) => request("POST", `api/scans/${id}/confirm`, { draft, keep_image: keepImage }),
  food: () => request("GET", "api/food"),
  discardFood: () => request("DELETE", "api/food"),
  confirmFood: () => request("POST", "api/food/confirm"),
  retryFoodLine: (id) => request("POST", `api/food/lines/${id}/retry`),
  removeFoodLine: (id) => request("DELETE", `api/food/lines/${id}`),
  editFoodRow: (id, changes) => request("PATCH", `api/food/rows/${id}`, { changes }),
  removeFoodRow: (id) => request("DELETE", `api/food/rows/${id}`),
  foodImage: (id, file) => {
    const form = new FormData();
    form.append("image", file, file.name);
    return request("POST", `api/food/rows/${id}/image`, form);
  },
};
