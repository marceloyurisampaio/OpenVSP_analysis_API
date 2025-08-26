import os
import sys  
import openvsp as vsp
from typing import Iterable, List, Tuple
import math


def drain_vsp_errors(prefix: str = "VSP") -> None:
    """Imprime e drena a fila de erros do OpenVSP (útil para diagnósticos)."""
    try:
        nerr = vsp.ErrorMgr.GetNumTotalErrors()
        if nerr:
            print(f"[{prefix}] {nerr} erro(s) reportado(s) pelo OpenVSP:")
            while vsp.ErrorMgr.GetNumTotalErrors() > 0:
                err = vsp.ErrorMgr.PopLastError()
                print(f"  - {err.m_ModuleName}: {err.m_ErrorString}")
    except Exception:
        # Em builds antigos, a API de erros pode ser diferente.
        pass



def ensure_vspaero_path(path: str) -> None:
    """Define caminho do VSPAERO se fornecido (por que: evitar falhas de binários não encontrados)."""
    if not path:
        return
    if os.path.isdir(path):
        try:
            vsp.SetVSPAEROPath(path)
            print(f"VSPAERO_PATH definido para: {path}")
        except Exception:
            # versões antigas não expõem o setter
            print("Aviso: sua versão do openvsp pode não suportar SetVSPAEROPath; seguindo assim mesmo.")
    else:
        print(f"Aviso: VSPAERO_PATH não é diretório válido: {path}")

def find_single_vsp3() -> str:
    files = [f for f in os.listdir('.') if f.lower().endswith('.vsp3')]
    print("Foram carregados os seguintes arquivos .vsp3:", files)
    if not files:
        sys.exit("ERRO: nenhum arquivo .vsp3 encontrado no diretório atual.")
    return files

def npts_from_range(a0: float, a1: float, da: float) -> int:
    if da == 0:
        raise ValueError("Passo não pode ser zero.")
    if (a1 - a0) / da < -1e-12:
        raise ValueError("Intervalo inconsistente com o passo (direção oposta).")
    span = a1 - a0
    # correção de arredondamento para passos decimais
    n = int(math.floor(span / da + 0.5)) + 1
    return max(1, n)

def set_input(analysis: str, name: str, values: Iterable) -> None:
    """Setter genérico tolerante a tipo (por que: entradas variam entre versões)."""
    vals = list(values) if isinstance(values, (list, tuple)) else [values]
    val0 = vals[0]
    if isinstance(val0, bool):
        vsp.SetBoolAnalysisInput(analysis, name, [bool(v) for v in vals])
    elif isinstance(val0, int) and not isinstance(val0, bool):
        vsp.SetIntAnalysisInput(analysis, name, [int(v) for v in vals])
    elif isinstance(val0, float):
        vsp.SetDoubleAnalysisInput(analysis, name, [float(v) for v in vals])
    else:
        vsp.SetStringAnalysisInput(analysis, name, [str(v) for v in vals])


def get_all_field_names(res_id: str) -> List[str]:
    """Tenta diferentes APIs para listar nomes de campos disponíveis."""
    try:
        return list(vsp.GetAllDataNames(res_id))  # presente em várias versões
    except Exception:
        pass
    try:
        return list(vsp.GetAllResultsNames(res_id))  # fallback em alguns builds
    except Exception:
        pass
    # último recurso: imprimir e retornar vazio
    try:
        vsp.PrintResults(res_id)
    except Exception:
        pass
    return []


def get_result_vec(res_id: str, keys: Iterable[str]) -> Tuple[str, List[float]]:
    """Retorna (chave_usada, vetor). Tenta várias chaves (por que: compatibilidade)."""
    for k in keys:
        try:
            vec = vsp.GetDoubleResults(res_id, k)
            if isinstance(vec, (list, tuple)) and len(vec) > 0:
                return k, list(vec)
        except Exception:
            pass
    raise KeyError(f"Não encontrei nenhuma das chaves: {list(keys)}\nDisponíveis: {get_all_field_names(res_id)}")


def choose_method_enum() -> int:
    """Escolhe enum do método aerodinâmico priorizando VORTEX_LATTICE (VLM)."""
    # Preferir nomes modernos
    for name in ("VORTEX_LATTICE", "VLM"):
        if hasattr(vsp, name):
            return int(getattr(vsp, name))
    # Fallbacks
    return int(getattr(vsp, "VLM", 0))
