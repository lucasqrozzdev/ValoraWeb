export function emailError(value) {
  const email = value.trim();
  return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)
    ? null
    : "Informe um e-mail válido.";
}

export function passwordError(value, confirmation) {
  const length = Array.from(value).length;
  if (length < 8 || length > 128) {
    return "A senha deve ter entre 8 e 128 caracteres.";
  }
  if (!/\p{L}/u.test(value)) {
    return "A senha deve conter ao menos uma letra.";
  }
  if (!/\p{Nd}/u.test(value)) {
    return "A senha deve conter ao menos um número.";
  }
  if (confirmation !== undefined && value !== confirmation) {
    return "A confirmação deve ser idêntica à senha.";
  }
  return null;
}

export function registrationErrors({ name, email, password, confirmation, acceptedTerms }) {
  const errors = {};
  if (!name.trim() || Array.from(name.trim()).length > 120) {
    errors.name = "Informe um nome com até 120 caracteres.";
  }
  const invalidEmail = emailError(email);
  if (invalidEmail) errors.email = invalidEmail;
  const invalidPassword = passwordError(password, confirmation);
  if (invalidPassword) {
    errors[password !== confirmation ? "confirmation" : "password"] =
      invalidPassword;
  }
  if (!acceptedTerms) {
    errors.accepted_terms =
      "É necessário aceitar os termos e a política de privacidade.";
  }
  return errors;
}
