async function request(method, path, body) {
  const res = await fetch(path, {
    method,
    headers: body ? { "content-type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.error ?? `${method} ${path} failed (${res.status})`);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  today: () => request("GET", "/api/today"),
  carousel: () => request("GET", "/api/carousel"),
  opinion: (recipeId, opinion) => request("PUT", `/api/recipes/${recipeId}/opinion`, { opinion }),
  warnings: () => request("GET", "/api/warnings"),
  recipes: () => request("GET", "/api/recipes"),
  eaten: (recipeId) => request("POST", "/api/today/eaten", { recipe_id: recipeId }),
  choose: (recipeId) => request("POST", "/api/today/choose", { recipe_id: recipeId }),
  removeStock: (id) => request("DELETE", `/api/stock/${id}`),
  opened: (id) => request("POST", `/api/stock/${id}/opened`),
  ingredients: () => request("GET", "/api/ingredients"),
  recipe: (id) => request("GET", `/api/recipes/${id}`),
  shop: (recipeId) => request("POST", "/api/shopping", { recipe_id: recipeId }),
};
