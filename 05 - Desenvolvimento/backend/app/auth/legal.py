TERMS = {
    "version": "draft-1.0",
    "title": "Termos de uso",
    "status": "Rascunho para validação",
    "paragraphs": [
        "O Valora é um protótipo para organização de finanças pessoais. As informações "
        "registradas são fornecidas pelo usuário e devem ser mantidas atualizadas.",
        "O usuário deve proteger suas credenciais e usar uma senha própria. O acesso "
        "pode ser encerrado a qualquer momento pela opção Sair.",
        "Este texto é um rascunho funcional. Os termos definitivos e a política de "
        "retenção ainda dependem de validação do responsável pelo produto.",
    ],
}

PRIVACY = {
    "version": "draft-1.0",
    "title": "Política de privacidade",
    "status": "Rascunho para validação",
    "paragraphs": [
        "O protótipo utiliza nome, e-mail e credenciais protegidas por hash para "
        "autenticar a conta. Senhas em texto claro não são armazenadas.",
        "Os dados são mantidos no banco SQLite configurado para a aplicação e usados "
        "para disponibilizar as funcionalidades do Valora. O protótipo não integra "
        "provedores externos de e-mail nem serviços bancários.",
        "O prazo de retenção e o procedimento de encerramento da conta estão pendentes "
        "de decisão. Este rascunho não substitui uma política aprovada.",
    ],
}


def legal_documents():
    return {
        "terms": {**TERMS, "version": TERMS["version"]},
        "privacy": {**PRIVACY, "version": PRIVACY["version"]},
    }
