import { afterEach, describe, expect, it, vi } from "vitest";
import {
  configurationApi,
  ensureActiveConfigurationItem,
} from "./api";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("ensureActiveConfigurationItem", () => {
  it("creates the default when it does not exist", async () => {
    const created = { id: 8, name: "Não informada", active: 1 };
    const create = vi.spyOn(configurationApi, "create").mockResolvedValue(created);

    await expect(
      ensureActiveConfigurationItem(
        { institutions: [] },
        "institutions",
        "Não informada",
        "csrf",
      ),
    ).resolves.toEqual(created);
    expect(create).toHaveBeenCalledWith(
      "institutions",
      { name: "Não informada" },
      "csrf",
    );
  });

  it("reactivates an existing default instead of creating a duplicate", async () => {
    const setActive = vi.spyOn(configurationApi, "setActive").mockResolvedValue({});
    const create = vi.spyOn(configurationApi, "create");

    await expect(
      ensureActiveConfigurationItem(
        { institutions: [{ id: 8, name: "Não informada", active: 0 }] },
        "institutions",
        "Não informada",
        "csrf",
      ),
    ).resolves.toEqual({ id: 8, name: "Não informada", active: 1 });
    expect(setActive).toHaveBeenCalledWith("institutions", 8, true, "csrf");
    expect(create).not.toHaveBeenCalled();
  });
});
