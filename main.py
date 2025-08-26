# file: vspaero_sweep_alpha_beta.py
"""
Varredura Alpha/Beta no VSPAEROSweep (OpenVSP) para **múltiplas** geometrias .vsp3,
com gráficos comparativos (todas as geometrias no mesmo plot).

Saídas por geometria:
- CSV: Alpha_deg, Beta_deg, CL, CD, Cm
Saídas agregadas:
- ./plots/compare_CL_vs_Alpha.png
- ./plots/compare_Cm_vs_Alpha.png
- ./plots/compare_CD_vs_Alpha.png

Ajustes importantes (robustez):
- Limpa resultados entre geometrias (evita contaminação).
- Procura o Polar **somente** nos filhos do sweep atual.
- (Opcional) limitar threads OpenMP via OMP_THREADS.
- Força escrita de arquivos pelo VSPAEROSweep (WriteFilesFlag, prefixo/dir).
- Fallback: se não houver ResultsID, parseia o .polar gravado em disco.
- Sanitiza séries (remove NaN/inf, ordena por alpha, remove duplicados).
"""
from __future__ import annotations

# ===================== IMPORTAÇÕES =====================
import os
import sys
import csv
import math
import time
from typing import List, Tuple, Dict, Any, Optional

from aux_functions import (
    drain_vsp_errors,
    ensure_vspaero_path,
    find_single_vsp3,       # <- retorna LISTA de .vsp3 no diretório
    npts_from_range,
    set_input,
    get_all_field_names,
    get_result_vec,
    choose_method_enum,
)

try:
    import openvsp as vsp
except Exception as exc:
    sys.exit("ERRO: não consegui importar 'openvsp'. Verifique a instalação/ambiente do OpenVSP.\n" + str(exc))

try:
    import matplotlib
    matplotlib.use("Agg")  # salva PNG sem abrir janela
    import matplotlib.pyplot as plt
    matplotlib.rcParams['text.usetex'] = False
    matplotlib.rcParams['mathtext.default'] = 'regular'
except Exception as exc:
    sys.exit("ERRO: matplotlib não disponível. Instale com 'pip install matplotlib'. " + str(exc))

# ===================== CONFIGURAÇÃO =====================
VSPAERO_PATH = r"C:\\OpenVSP"  # opcional

# (Opcional) limitar threads OMP para reduzir uso de memória em malhas grandes
OMP_THREADS: Optional[int] = 4  # ex.: 8 para limitar a 8 threads

# Varredura Alpha (graus)
ALPHA_START = -1.0
ALPHA_END   = 10.0
ALPHA_STEP  = 0.5

# Varredura Beta (graus)
BETA_START  = 0.0
BETA_END    = 0.0
BETA_STEP   = 1.0

# Método aerodinâmico (prioriza VLM)
PREFER_VLM = True

# Saída CSV
WRITE_CSV = True
CSV_NAME  = "vspaero_sweep.csv"  # dica: use "{stem}_sweep.csv" para nomear por geometria

# Saída de gráficos
SAVE_PLOTS   = True
PLOTS_OUTDIR = "plots"

# ===================== FUNÇÕES AUXILIARES LOCAIS =====================
ALPHA_KEYS = ["Alpha", "ALPHA", "AngleOfAttack"]
BETA_KEYS  = ["Beta", "BETA", "Sideslip"]
CL_KEYS    = ["CL", "CLtot", "CL_total", "CLTotal"]
CD_KEYS    = ["CDi", "CD", "CDtot", "CD_total", "CDTotal", "TotalCD"]
CM_KEYS    = ["CMy", "Cm", "CM", "Cmtot", "CM_total", "CMTotal"]


def _ensure_outdir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _make_csv_name(stem: str) -> str:
    if "{stem}" in CSV_NAME:
        return CSV_NAME.format(stem=stem)
    base, ext = os.path.splitext(CSV_NAME)
    ext = ext or ".csv"
    return f"{stem}__{base}{ext}"


def _sanitize_series(alpha, cl, cd, cm):
    """Remove NaN/inf, ordena por alpha, elimina duplicatas mantendo o primeiro."""
    triplets = []
    for a, c1, c2, c3 in zip(alpha, cl, cd, cm):
        try:
            fa = float(a); fc1 = float(c1); fc2 = float(c2); fc3 = float(c3)
        except Exception:
            continue
        if all(math.isfinite(v) for v in (fa, fc1, fc2, fc3)):
            triplets.append((fa, fc1, fc2, fc3))
    if not triplets:
        return [], [], [], []
    # ordena por alpha
    triplets.sort(key=lambda t: t[0])
    dedup = []
    seen = set()
    for t in triplets:
        if t[0] in seen:  # alpha duplicado
            continue
        seen.add(t[0])
        dedup.append(t)
    a = [t[0] for t in dedup]
    c1 = [t[1] for t in dedup]
    c2 = [t[2] for t in dedup]
    c3 = [t[3] for t in dedup]
    return a, c1, c2, c3


def _plot_comparative_curves(results: List[Dict[str, Any]], outdir: str, show: bool = False) -> None:
    # filtra séries vazias
    results = [r for r in results if r.get("alpha") and len(r["alpha"]) >= 2]
    if not results:
        print("[AVISO] Sem resultados agregados para plotar.")
        return
    _ensure_outdir(outdir)
    xmin = min(min(r["alpha"]) for r in results)
    xmax = max(max(r["alpha"]) for r in results)

    def _plot_one(ykey: str, ylabel: str, fname: str) -> None:
        plt.figure(figsize=(7.0, 4.5), dpi=110)
        for r in results:
            plt.plot(r["alpha"], r[ykey], marker="o", markersize=3, linewidth=1.2, label=r["label"])
        plt.xlabel("Alpha (deg)")
        plt.ylabel(ylabel)
        plt.xlim(xmin, xmax)
        plt.grid(True, which="both", alpha=0.3)
        plt.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
        outpath = os.path.join(outdir, fname)
        plt.tight_layout()
        plt.savefig(outpath, dpi=200, bbox_inches="tight")
        plt.close()
        print(f"[OK] Plot salvo: {outpath}")

    _plot_one("cl", "CL (-)", "compare_CL_vs_Alpha.png")
    _plot_one("cm", "Cm (-)", "compare_Cm_vs_Alpha.png")
    _plot_one("cd", "CD (-)", "compare_CD_vs_Alpha.png")


def _find_results_for_polar(res_sw: str) -> Optional[str]:
    """
    Retorna um ResultsID contendo arrays de polar, procurando SOMENTE nos filhos
    do sweep atual (res_sw). Prioridade: VSPAERO_Polar > VSPAERO_Wrapper.
    """
    try:
        children = list(vsp.GetStringResults(res_sw, "ResultsVec"))
    except Exception:
        children = []

    # 1) Polar gerado pelo sweep atual
    for rid in children:
        try:
            if vsp.GetResultsName(rid) == "VSPAERO_Polar":
                return rid
        except Exception:
            pass

    # 2) Wrapper (fallback) gerado pelo sweep atual
    for rid in children:
        try:
            if vsp.GetResultsName(rid) == "VSPAERO_Wrapper":
                return rid
        except Exception:
            pass

    # Sem fallback global de propósito para evitar contaminação.
    return None


def _extract_arrays_from_results(rid: str, beta_fallback: float) -> Tuple[list, list, list, list, list]:
    try:
        nm = vsp.GetResultsName(rid)
    except Exception:
        nm = "(desconhecido)"
    print(f"[INFO] Usando ResultsID: {rid} ({nm})")

    avail = get_all_field_names(rid)
    print("Chaves disponíveis:", ", ".join(avail) if avail else "(indisponível)")

    k_alpha, alphas = get_result_vec(rid, ALPHA_KEYS)
    print(f"Alpha -> chave: {k_alpha}")

    try:
        k_beta, betas = get_result_vec(rid, BETA_KEYS)
        print(f"Beta  -> chave: {k_beta}")
    except Exception:
        betas = [beta_fallback] * len(alphas)
        print("[AVISO] Beta não presente; usando valor fixo do sweep.")

    k_cl, cl = get_result_vec(rid, CL_KEYS)
    print(f"CL    -> chave: {k_cl}")

    k_cd, cd = get_result_vec(rid, CD_KEYS)
    print(f"CD    -> chave: {k_cd}")

    k_cm, cm = get_result_vec(rid, CM_KEYS)
    print(f"Cm    -> chave: {k_cm}")

    if not (len(alphas) == len(cl) == len(cd) == len(cm)):
        raise RuntimeError(
            f"Tamanhos inconsistentes: len(alpha)={len(alphas)}, len(CL)={len(cl)}, len(CD)={len(cd)}, len(Cm)={len(cm)}"
        )
    if len(alphas) == 0:
        raise RuntimeError("Resultados vazios (alphas == 0)")

    return alphas, betas, cl, cd, cm


def _parse_polar_file(path: str) -> Tuple[list, list, list, list, list]:
    """Leitura robusta de arquivo .polar (.polar ou .polar.csv)."""
    alpha, beta, cl, cd, cm = [], [], [], [], []
    header = None
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = [p for p in s.replace(",", " ").split() if p]
            # Detecta cabeçalho com nomes
            if header is None and any(x.lower() in ("alpha", "cl", "cd", "cm", "beta") for x in parts):
                header = [x.lower() for x in parts]
                continue
            if header:
                def idx(name, default=None):
                    try:
                        return header.index(name)
                    except ValueError:
                        return default
                try:
                    ia = idx("alpha", 0)
                    ib = idx("beta", None)
                    icl = idx("cl", 1)
                    icd = idx("cd", 2)
                    icm = idx("cm", 3)
                    a = float(parts[ia])
                    b = float(parts[ib]) if (ib is not None and ib < len(parts)) else 0.0
                    clv = float(parts[icl]); cdv = float(parts[icd]); cmv = float(parts[icm])
                except Exception:
                    continue
            else:
                # formato clássico (sem cabeçalho): Alpha CL CD CM ...
                if len(parts) < 4:
                    continue
                try:
                    a = float(parts[0]); clv = float(parts[1]); cdv = float(parts[2]); cmv = float(parts[3])
                    b = 0.0
                except Exception:
                    continue
            alpha.append(a); beta.append(b); cl.append(clv); cd.append(cdv); cm.append(cmv)

    if not alpha:
        raise RuntimeError("Arquivo .polar sem dados úteis.")
    return alpha, beta, cl, cd, cm


def _run_one_geometry(geom_path: str) -> Dict[str, Any] | None:
    abs_geom = os.path.abspath(geom_path)
    stem = os.path.splitext(os.path.basename(abs_geom))[0]
    print("\n" + "="*72)
    print(f"Carregando geometria: {abs_geom}")
    print("="*72)

    # Zera resultados globais para não “vazar” entre geometrias
    try:
        vsp.ClearAllResults()
    except Exception:
        pass

    vsp.ClearVSPModel()
    if not os.path.isfile(abs_geom):
        print(f"[ERRO] Arquivo não encontrado: {abs_geom}")
        return None

    vsp.ReadVSPFile(abs_geom)
    try:
        vsp.Update()
    except Exception:
        pass
    drain_vsp_errors("load")

    # --------------------- ComputeGeometry ---------------------
    analysis_cg = "VSPAEROComputeGeometry"
    vsp.SetAnalysisInputDefaults(analysis_cg)

    # compat: algumas versões aceitam 0 args, outras aceitam preferência como string
    try:
        method_enum = choose_method_enum()
    except TypeError:
        method_enum = choose_method_enum("VLM" if PREFER_VLM else "PANEL")

    set_input(analysis_cg, "AnalysisMethod", [method_enum])

    print("[INFO] Executando:", analysis_cg)
    res_cg = vsp.ExecAnalysis(analysis_cg)
    if not res_cg:
        drain_vsp_errors("ComputeGeometry")
        print("[ERRO] Falha em VSPAEROComputeGeometry (res_id vazio). Pulando esta geometria.")
        return None
    drain_vsp_errors("ComputeGeometry")

    # ------------------------- Sweep --------------------------
    analysis_sw = "VSPAEROSweep"
    vsp.SetAnalysisInputDefaults(analysis_sw)

    set_input(analysis_sw, "AnalysisMethod", [method_enum])

    na = npts_from_range(ALPHA_START, ALPHA_END, ALPHA_STEP)
    nb = npts_from_range(BETA_START,  BETA_END,  BETA_STEP)

    set_input(analysis_sw, "AlphaStart", [float(ALPHA_START)])
    set_input(analysis_sw, "AlphaEnd",   [float(ALPHA_END)])
    set_input(analysis_sw, "AlphaNpts",  [int(na)])

    set_input(analysis_sw, "BetaStart",  [float(BETA_START)])
    set_input(analysis_sw, "BetaEnd",    [float(BETA_END)])
    set_input(analysis_sw, "BetaNpts",   [int(nb)])

    # Referências do veículo, quando disponível
    try:
        set_input(analysis_sw, "RefFlag", [2])  # 2 = valores de referência do veículo
    except Exception:
        pass

    # ====== garantir saída em disco p/ varredura ======
    file_prefix = os.path.join(os.getcwd(), f"{stem}_DegenGeom")

    ok_flag = False
    for key in ("WriteFilesFlag",):
        try:
            set_input(analysis_sw, key, [1])      # força vspaero a gravar .polar/.history/.lod
            ok_flag = True
        except Exception:
            pass
    if not ok_flag:
        print("[AVISO] Não consegui setar WriteFilesFlag (versão antiga?).")

    # Algumas versões usam nomes diferentes para dir de escrita
    for key in ("FileWriteDir", "FileDir"):
        try:
            set_input(analysis_sw, key, [os.getcwd()])
        except Exception:
            pass

    # Prefixo completo do nome de arquivo (sem extensão)
    for key in ("FilePrefix",):
        try:
            set_input(analysis_sw, key, [file_prefix])
        except Exception:
            pass

    print("[INFO] Executando:", analysis_sw)
    try:
        vsp.Update()
    except Exception:
        pass

    res_sw = vsp.ExecAnalysis(analysis_sw)
    if not res_sw:
        drain_vsp_errors("Sweep")
        print("[ERRO] Falha em VSPAEROSweep (res_id vazio). Pulando esta geometria.")
        return None
    drain_vsp_errors("Sweep")

    # ---------------------- Resultados ------------------------
    rid = _find_results_for_polar(res_sw)

    if not rid:
        print("[INFO] Polar interno não encontrado. Tentando ler o arquivo .polar gerado em disco...")
        candidates = [file_prefix + ".polar", file_prefix + ".polar.csv"]

        # Aguarda até 1 hora para encontrar o arquivo .polar
        print(f"[INFO] Aguardando arquivo .polar ({candidates})...")
        deadline = time.time() + 3600  # 1 hora de timeout
        found = None
        while time.time() < deadline and not found:
            for p in candidates:
                if os.path.isfile(p) and os.path.getsize(p) > 0:
                    found = p
                    break
            if not found:
                time.sleep(0.5)

        if not found:
            # último diagnóstico útil
            print(f"[ERRO] Nem ResultsID nem .polar em disco ({candidates}).")
            drain_vsp_errors("no_polar")
            return None

        try:
            alphas, betas, cl, cd, cm = _parse_polar_file(found)
            print(f"[OK] Lido polar de: {found}")
        except Exception as e:
            print(f"[ERRO] Falha ao ler '{found}': {e}")
            return None
    else:
        # extrai dos Results
        alphas, betas, cl, cd, cm = _extract_arrays_from_results(rid, beta_fallback=BETA_START)

    # ------------------------ CSV ----------------------------
    if WRITE_CSV:
        csv_name = _make_csv_name(stem)
        with open(csv_name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Alpha_deg", "Beta_deg", "CL", "CD", "Cm"])
            for a, b, clv, cdv, cmv in zip(alphas, betas, cl, cd, cm):
                w.writerow([a, b, clv, cdv, cmv])
        print(f"[OK] CSV salvo: {csv_name}")

    # Sanitiza e valida
    a2, cl2, cd2, cm2 = _sanitize_series(alphas, cl, cd, cm)
    if len(a2) < 2:
        print(f"[ERRO] '{stem}': resultados vazios/degenerados após sanitização. Pulando.")
        return None

    # Ajusta beta ao novo tamanho (fallback caso não exista)
    betas2 = betas[:len(a2)] if betas else [BETA_START] * len(a2)

    return {
        "label": os.path.basename(stem),
        "alpha": a2,
        "beta":  betas2,
        "cl":    cl2,
        "cd":    cd2,
        "cm":    cm2,
    }


# =============================== INÍCIO ===============================
if __name__ == "__main__":
    if OMP_THREADS and OMP_THREADS > 0:
        os.environ["OMP_NUM_THREADS"] = str(OMP_THREADS)  # por que: limitar uso de RAM/CPU
        print(f"[INFO] OMP_NUM_THREADS={OMP_THREADS}")

    print("OpenVSP versão:", getattr(vsp, "GetVSPVersion", lambda: "(desconhecida)")())
    drain_vsp_errors("init")
    ensure_vspaero_path(VSPAERO_PATH)

    # Agora pegamos a LISTA de .vsp3 e iteramos
    GEOM_PATHS = find_single_vsp3()
    if isinstance(GEOM_PATHS, str):
        GEOM_PATHS = [GEOM_PATHS]

    if not GEOM_PATHS:
        sys.exit("ERRO: nenhum arquivo .vsp3 encontrado no diretório atual.")

    print(f"Encontradas {len(GEOM_PATHS)} geometria(s) .vsp3. Iniciando varreduras...")

    AGG_RESULTS: List[Dict[str, Any]] = []
    for gp in GEOM_PATHS:
        try:
            r = _run_one_geometry(gp)
            if r is not None:
                AGG_RESULTS.append(r)
        except Exception as e:
            print(f"[ERRO] Exceção ao processar '{gp}': {e}")
            drain_vsp_errors("exception")

    # Ordena por rótulo para facilitar leitura nos gráficos
    AGG_RESULTS.sort(key=lambda d: d["label"])

    # Plot comparativo (todas as geometrias juntas)
    if SAVE_PLOTS and AGG_RESULTS:
        _plot_comparative_curves(AGG_RESULTS, PLOTS_OUTDIR, show=False)
