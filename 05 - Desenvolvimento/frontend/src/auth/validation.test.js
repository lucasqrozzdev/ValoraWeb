import { describe, expect, it } from "vitest";
import {
  emailError,
  passwordError,
  registrationErrors,
} from "./validation";

describe("auth form validation", () => {
  it("checks email structure", () => {
    expect(emailError("ana@example.com")).toBeNull();
    expect(emailError("ana.example.com")).toBe("Informe um e-mail válido.");
    expect(emailError("ana@localhost")).toBe("Informe um e-mail válido.");
  });

  it("applies the server password policy and matching confirmation", () => {
    expect(passwordError("Senha123")).toBeNull();
    expect(passwordError("Senha12")).toContain("8 e 128");
    expect(passwordError("SomenteLetras")).toContain("número");
    expect(passwordError("12345678")).toContain("letra");
    expect(passwordError("Senha123", "Outra123")).toContain("idêntica");
    expect(passwordError("Árvore123")).toBeNull();
  });

  it("requires a name and explicit consent during registration", () => {
    expect(
      registrationErrors({
        name: "",
        email: "ana@example.com",
        password: "Senha123",
        confirmation: "Senha123",
        acceptedTerms: false,
      }),
    ).toEqual({
      name: "Informe um nome com até 120 caracteres.",
      accepted_terms: "É necessário aceitar os termos e a política de privacidade.",
    });
  });
});
