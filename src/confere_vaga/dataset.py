"""Deterministic synthetic dataset of job ads labelled legit vs. scam.

The ads are generated from Portuguese templates with randomised slots
(company, role, city, salary, contact). Scam ads combine subsets of the
real-world signals documented in features.py; legitimate ads describe a
named company, a selection process and a compatible salary.

This dataset is synthetic: it exists to train and evaluate the triage
model, not to represent real job boards.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class Ad:
    title: str
    company: str
    description: str
    salary: str
    contact: str
    label: str  # "golpe" or "legitima"
    signals: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return f"{self.title}\n{self.company}\n{self.description}\n{self.salary}\n{self.contact}"


ROLES = [
    ("Auxiliar Administrativo", 2300),
    ("Atendente de Loja", 2400),
    ("Vendedor", 2800),
    ("Operador de Caixa", 2200),
    ("Programador Júnior", 4500),
    ("Analista de Suporte", 3800),
    ("Motorista Entregador", 3400),
    ("Recepcionista", 2300),
    ("Estoquista", 2250),
    ("Assistente de Marketing", 3200),
]

CITIES = ["São Paulo/SP", "Campinas/SP", "Belo Horizonte/MG", "Curitiba/PR",
          "Rio de Janeiro/RJ", "Fortaleza/CE", "Porto Alegre/RS", "Recife/PE"]

LEGIT_COMPANIES = [
    ("TechBrasil Sistemas LTDA", "12.345.678/0001-90"),
    ("LogiNorte Transportes SA", "98.765.432/0001-10"),
    ("Varejo Prime Comércio LTDA", "11.222.333/0001-44"),
    ("SaúdeVida Clínicas LTDA", "55.666.777/0001-88"),
    ("Constrular Engenharia SA", "33.444.555/0001-66"),
    ("AgroVale Alimentos LTDA", "77.888.999/0001-00"),
    ("EducaMais Cursos LTDA", "44.555.666/0001-77"),
    ("Financeira Horizonte SA", "22.333.444/0001-55"),
]

LEGIT_TEMPLATES = [
    (
        "A {company} (CNPJ {cnpj}), localizada em {city}, contrata {role}. "
        "Requisitos: ensino médio completo, experiência de 1 ano na função e disponibilidade para início imediato. "
        "Oferecemos salário de R$ {salary}, vale-transporte, vale-refeição e plano de saúde. "
        "Processo seletivo: análise de currículo, entrevista com o RH e entrevista com o gestor da área. "
        "Envie seu currículo para o e-mail corporativo abaixo até o fim do mês."
    ),
    (
        "Estamos com uma vaga aberta para {role} na {company} (CNPJ {cnpj}), unidade de {city}. "
        "Atividades: rotinas da área, atendimento interno e apoio à equipe. "
        "Buscamos profissional organizado, com boa comunicação e conhecimento básico de informática. "
        "Salário de R$ {salary} + benefícios (VT, VR e convênio médico). "
        "As etapas do processo seletivo são: triagem de currículos, teste prático e entrevista presencial. "
        "Candidaturas pelo nosso portal de carreiras ou pelo e-mail corporativo."
    ),
    (
        "A {company} (CNPJ {cnpj}) busca {role} para atuar em {city}, em regime CLT. "
        "Requisitos desejáveis: experiência anterior na função e ensino superior cursando ou completo. "
        "Remuneração de R$ {salary} mensais, com plano de carreira e treinamentos internos gratuitos. "
        "Nosso processo seletivo é composto por análise de currículo, dinâmica de grupo e entrevista final. "
        "Interessados devem se candidatar pelo site oficial da empresa."
    ),
    (
        "Oportunidade para {role} na {company} (CNPJ {cnpj}), em {city}. "
        "O profissional será responsável pelas rotinas operacionais da área e pelo suporte às demandas internas. "
        "Oferecemos salário de R$ {salary}, vale-transporte, vale-alimentação e participação nos resultados. "
        "O processo seletivo inclui triagem, entrevista com recrutamento e seleção e exame admissional após a aprovação. "
        "Envie seu currículo para o e-mail corporativo informando o cargo no assunto."
    ),
]

SCAM_SIGNAL_SNIPPETS = {
    "pede_pagamento": [
        "Para garantir sua vaga, faça um Pix de R$ 89,90 referente ao treinamento inicial.",
        "É necessário pagar uma taxa de inscrição de R$ 49,90 para participar do processo.",
        "Deposite R$ 120,00 para o kit de material e uniforme antes de começar.",
        "Pagamento antecipado de R$ 75,00 do exame admissional via Pix para reservar a vaga.",
    ],
    "pede_codigo": [
        "Me passe o código de verificação que chegou no seu celular para confirmar o cadastro.",
        "Envie o código que você recebeu por SMS para validar sua candidatura agora.",
        "Para confirmar, informe o código de verificação e a senha do seu e-mail.",
    ],
    "pagamento_por_tarefas": [
        "Ganhe dinheiro curtindo vídeos e avaliando produtos pelo celular, pagamento por tarefa concluída.",
        "Trabalhe de casa avaliando produtos e seguindo perfis, recebendo por cada tarefa.",
        "Renda extra simples: curta vídeos, responda pesquisas e receba por tarefa todos os dias.",
    ],
    "salario_irreal": [
        "Salário de R$ 9.500,00 mensais sem experiência, trabalhando apenas 2 horas por dia.",
        "Ganhe R$ 800,00 por dia de casa, sem precisar de experiência nem estudo.",
        "Remuneração de R$ 12.000,00 por mês para iniciantes, vagas para todo o Brasil.",
    ],
    "urgencia": [
        "Comece hoje mesmo, últimas vagas disponíveis!",
        "Urgente: só hoje, vagas limitadas, garanta já a sua!",
        "Contratação imediata, não perca tempo, restam poucas vagas!",
    ],
    "contato_whatsapp_pessoal": [
        "Chama no zap: (11) 98765-4321 e fale direto com o recrutador.",
        "Me chama no WhatsApp pessoal para mais detalhes, não respondo e-mail.",
        "Interessados, chamar no WhatsApp (21) 97654-3210, atendimento rápido.",
    ],
    "pede_documentos_antes": [
        "Envie foto do RG e do CPF e uma selfie com o documento para adiantar seu cadastro.",
        "Mande cópia do CPF e foto do documento antes da entrevista para liberar sua vaga.",
        "Precisamos da foto do seu RG e uma selfie segurando o documento ainda hoje.",
    ],
    "link_encurtado": [
        "Cadastre-se pelo link: bit.ly/vaga-emprego-2026 e finalize sua inscrição.",
        "Acesse abre.ai/emprego-rapido e preencha seus dados para começar.",
        "Inscrição pelo link encurtado: tinyurl.com/vagas-hoje",
    ],
    "empresa_generica": [
        "Grande empresa do ramo contrata com urgência para início imediato.",
        "Empresa confidencial de grande porte está contratando para diversas áreas.",
        "Empresa do ramo de serviços busca colaboradores para trabalho remoto.",
    ],
    "erros_portugues": [
        "Otima oportunidade pra voce trabalhar de casa ganhando bem sem experiencia",
        "Vaga escelente pra quem quer renda extra nao perca essa chance unica",
        "Trabalhe conosco e ganhe dinhero rapido sem sair de casa aproveita",
    ],
    "pede_dados_bancarios": [
        "Informe seus dados bancários (agência e conta) para receber o primeiro pagamento.",
        "Envie o número do cartão e os dados da conta para cadastro do pagamento.",
        "Precisamos da sua agência e conta corrente para depositar o adiantamento.",
    ],
    "sem_processo_seletivo": [
        "Sem entrevista, contratação direta pelo WhatsApp, é só chamar e começar.",
        "Não precisa de currículo nem entrevista, basta confirmar interesse.",
        "Contratação sem processo seletivo, direto ao ponto.",
    ],
}

SCAM_BASE_TEMPLATES = [
    "Vaga de {role} para trabalho remoto em todo o Brasil. {signals}",
    "Estamos contratando {role} com início imediato. {signals}",
    "Oportunidade imperdível para {role}, trabalho de casa. {signals}",
    "Contrata-se {role} para começar esta semana. {signals}",
]

SCAM_COMPANIES = ["Empresa Confidencial", "Grande Empresa", "RH Contratações", "Vagas Brasil RH", ""]


def _money(value: float) -> str:
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _make_legit(rng: random.Random) -> Ad:
    role, median = rng.choice(ROLES)
    company, cnpj = rng.choice(LEGIT_COMPANIES)
    city = rng.choice(CITIES)
    salary = median * rng.uniform(0.9, 1.25)
    template = rng.choice(LEGIT_TEMPLATES)
    description = template.format(
        company=company, cnpj=cnpj, city=city, role=role, salary=_money(salary)
    )
    domain = company.split()[0].lower().replace("ç", "c")
    return Ad(
        title=f"{role} — {city}",
        company=company,
        description=description,
        salary=f"R$ {_money(salary)}",
        contact=f"rh@{domain}.com.br",
        label="legitima",
        signals=[],
    )


def _make_scam(rng: random.Random) -> Ad:
    role, _median = rng.choice(ROLES)
    n_signals = rng.randint(2, 4)
    chosen = rng.sample(sorted(SCAM_SIGNAL_SNIPPETS), n_signals)
    snippets = [rng.choice(SCAM_SIGNAL_SNIPPETS[s]) for s in chosen]
    description = rng.choice(SCAM_BASE_TEMPLATES).format(
        role=role, signals=" ".join(snippets)
    )
    company = rng.choice(SCAM_COMPANIES)
    salary = ""
    if "salario_irreal" in chosen:
        salary = rng.choice(["R$ 9.500,00", "R$ 12.000,00", "R$ 800,00/dia"])
    contact = "(11) 98765-4321 (WhatsApp)" if "contato_whatsapp_pessoal" in chosen else "via link de inscrição"
    return Ad(
        title=f"{role} — URGENTE" if "urgencia" in chosen else f"{role} remoto",
        company=company,
        description=description,
        salary=salary,
        contact=contact,
        label="golpe",
        signals=chosen,
    )


def generate_dataset(n_per_class: int = 120, seed: int = 42) -> list[Ad]:
    rng = random.Random(seed)
    ads = [_make_legit(rng) for _ in range(n_per_class)]
    ads += [_make_scam(rng) for _ in range(n_per_class)]
    rng.shuffle(ads)
    return ads


def split_dataset(
    ads: list[Ad], train_ratio: float = 0.7, seed: int = 42
) -> tuple[list[Ad], list[Ad]]:
    """Stratified split: same class proportion in train and test."""
    rng = random.Random(seed)
    train: list[Ad] = []
    test: list[Ad] = []
    for label in ("golpe", "legitima"):
        group = [a for a in ads if a.label == label]
        rng.shuffle(group)
        cut = int(len(group) * train_ratio)
        train += group[:cut]
        test += group[cut:]
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test
