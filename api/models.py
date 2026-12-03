"""Modelos de entrada. Aqui ficam as validações do servidor (RN17); as
mensagens de erro vão em português para aparecer direto na tela."""
from datetime import date
from typing import Annotated, Literal, Optional
from pydantic import AfterValidator, BaseModel, EmailStr
from utils import hoje


def _intervalo(rotulo, minimo, maximo, unidade=""):
    def f(v):
        if not (minimo <= v <= maximo):
            raise ValueError(f"{rotulo} deve ficar entre {minimo} e {maximo}{unidade}.")
        return v
    return f


def _positivo(rotulo):
    def f(v):
        if v <= 0:
            raise ValueError(f"{rotulo} deve ser maior que 0.")
        return v
    return f


def _senha(v):
    if len(v) < 8:
        raise ValueError("A senha precisa ter no mínimo 8 caracteres.")
    if len(v.encode()) > 72:
        raise ValueError("A senha é muito longa (máximo de 72 bytes).")
    return v


def _nome(v):
    v = v.strip()
    if not v or len(v) > 100:
        raise ValueError("Digite um nome com até 100 caracteres.")
    return v


def _nome_alimento(v):
    v = v.strip()
    if not v or len(v) > 200:
        raise ValueError("Digite o nome do alimento (até 200 caracteres).")
    return v


def _data_passada(v):
    if v > hoje():
        raise ValueError("A data não pode ser futura.")
    return v


def _nascimento(v):
    if v > hoje() or v.year < 1900:
        raise ValueError("Data de nascimento inválida.")
    return v


Nome = Annotated[str, AfterValidator(_nome)]
Senha = Annotated[str, AfterValidator(_senha)]
Peso = Annotated[float, AfterValidator(_intervalo("O peso", 20, 300, " kg"))]
Altura = Annotated[int, AfterValidator(_intervalo("A altura", 100, 250, " cm"))]
MetaKcal = Annotated[int, AfterValidator(_intervalo("A meta de calorias", 500, 10000, " kcal"))]
Agua = Annotated[int, AfterValidator(_intervalo("A quantidade de água", 50, 2000, " ml"))]
Kcal100 = Annotated[float, AfterValidator(_intervalo("As calorias por 100 g", 0, 1000, " kcal"))]
Macro = Annotated[float, AfterValidator(_intervalo("O nutriente", 0, 1000, " g"))]
Passos = Annotated[int, AfterValidator(_positivo("A quantidade de passos"))]
Duracao = Annotated[int, AfterValidator(_positivo("A duração"))]
Gramas = Annotated[float, AfterValidator(_positivo("A quantidade em gramas"))]
NomeAlimento = Annotated[str, AfterValidator(_nome_alimento)]
DataPassada = Annotated[date, AfterValidator(_data_passada)]
Nascimento = Annotated[date, AfterValidator(_nascimento)]
Sexo = Literal["masculino", "feminino"]


class Cadastro(BaseModel):
    nome: Nome
    email: EmailStr
    senha: Senha
    sexo: Optional[Sexo] = None
    peso_kg: Optional[Peso] = None
    altura_cm: Optional[Altura] = None
    data_nascimento: Optional[Nascimento] = None


class Login(BaseModel):
    email: EmailStr
    senha: str


class Recuperar(BaseModel):
    email: EmailStr


class Redefinir(BaseModel):
    codigo: str
    nova_senha: Senha


class PerfilUpdate(BaseModel):
    """Só os campos enviados mudam. Enviar null limpa os campos opcionais."""
    nome: Optional[Nome] = None
    email: Optional[EmailStr] = None
    sexo: Optional[Sexo] = None
    altura_cm: Optional[Altura] = None
    data_nascimento: Optional[Nascimento] = None
    meta_kcal_dia: Optional[MetaKcal] = None
    tema: Optional[Literal["claro", "escuro"]] = None
    cor_fundo: Optional[Literal["azul", "verde", "cinza"]] = None


class TrocaSenha(BaseModel):
    senha_atual: str
    nova_senha: Senha


class ExcluirConta(BaseModel):
    senha: str


class PassoIn(BaseModel):
    quantidade: Passos
    data: Optional[DataPassada] = None
    duracao_min: Optional[Duracao] = None


class AguaIn(BaseModel):
    quantidade_ml: Agua
    data: Optional[DataPassada] = None


class PesoIn(BaseModel):
    peso_kg: Peso
    data: Optional[DataPassada] = None


class MetaPesoIn(BaseModel):
    meta_peso_kg: Optional[Peso] = None


class AlimentoIn(BaseModel):
    nome: NomeAlimento
    kcal_100g: Kcal100
    proteina_100g: Optional[Macro] = None
    carboidrato_100g: Optional[Macro] = None
    gordura_100g: Optional[Macro] = None


class AlimentoExterno(BaseModel):
    id_externo: str


class RefeicaoIn(BaseModel):
    id_alimento: int
    quantidade_g: Gramas
    refeicao: Literal["cafe", "almoco", "jantar", "lanche"]
    data: Optional[DataPassada] = None
