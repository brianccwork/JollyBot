import { getStore } from "@netlify/blobs";
import { Repository } from "./repository.mjs";

export function productionRepository(settings) {
  // Site-wide store: survives deployments. Strong reads plus ETag CAS protect limits.
  return new Repository(getStore({name:settings.storeName,consistency:"strong"}));
}
