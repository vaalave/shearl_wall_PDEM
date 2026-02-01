import os
import sys
import math
import time
import pandas as pd
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, as_completed
import openseespy.opensees as ops
import sys, os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

def plot_fiber_section(out_png_path, *, WSec, TSec, CSec, WCol, dSR1, dSR2):
    """
    Visualize the fiber section (concrete patches + rebar layers) and save as PNG/SVG.
    Section local coordinates: y = width direction, z = thickness direction.
    """
    try:
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
    except Exception as e:
        print(f"[WARN] Skip section plotting (matplotlib unavailable): {e}", flush=True)
        return

    pa1 = TSec / 2.0
    pa2 = WSec / 2.0

    def _linspace(a, b, n):
        if n <= 1:
            return [a]
        step = (b - a) / (n - 1)
        return [a + i * step for i in range(n)]

    # Concrete patches (yI, zI, yJ, zJ) follow OpenSees "patch rect" convention.
    patches = [
        ("CC-left", (-pa2 + CSec, -pa1 + CSec, -pa2 + WCol, pa1 - CSec), "cc"),
        ("CC-right", (pa2 - WCol, -pa1 + CSec, pa2 - CSec, pa1 - CSec), "cc"),
        ("UC-web", (-pa2 + WCol, -pa1 + CSec, pa2 - WCol, pa1 - CSec), "uc_web"),
        ("UC-bottom", (-pa2, -pa1, pa2, -pa1 + CSec), "uc_cover"),
        ("UC-top", (-pa2, pa1 - CSec, pa2, pa1), "uc_cover"),
        ("UC-left", (-pa2, -pa1 + CSec, -pa2 + CSec, pa1 - CSec), "uc_cover"),
        ("UC-right", (pa2 - CSec, -pa1 + CSec, pa2, pa1 - CSec), "uc_cover"),
    ]

    # Rebar layers: straight line with equally spaced bars including ends (OpenSees layer straight).
    rebars = [
        ("SR1-left-bot", 4, -pa2 + CSec, -pa1 + CSec, -pa2 + WCol, -pa1 + CSec, dSR1, "sr1"),
        ("SR1-left-top", 4, -pa2 + CSec, pa1 - CSec, -pa2 + WCol, pa1 - CSec, dSR1, "sr1"),
        ("SR1-right-bot", 4, pa2 - WCol, -pa1 + CSec, pa2 - CSec, -pa1 + CSec, dSR1, "sr1"),
        ("SR1-right-top", 4, pa2 - WCol, pa1 - CSec, pa2 - CSec, pa1 - CSec, dSR1, "sr1"),
        ("SR2-web-bot", 6, -pa2 + WCol, -pa1 + CSec, pa2 - WCol, -pa1 + CSec, dSR2, "sr2"),
        ("SR2-web-top", 6, -pa2 + WCol, pa1 - CSec, pa2 - WCol, pa1 - CSec, dSR2, "sr2"),
    ]

    colors = {
        "cc": ("#D55E00", 0.22),       # edge core (confined)
        "uc_web": ("#0072B2", 0.14),   # web core (unconfined)
        "uc_cover": ("#56B4E9", 0.10), # cover (unconfined)
        "sr1": "#111111",             # longitudinal bars
        "sr2": "#009E73",             # web bars
    }

    fig, ax = plt.subplots(figsize=(8.6, 3.2), dpi=140)
    ax.set_aspect("equal", adjustable="box")

    legend_done = set()
    for _name, (yI, zI, yJ, zJ), kind in patches:
        ymin, ymax = (yI, yJ) if yI <= yJ else (yJ, yI)
        zmin, zmax = (zI, zJ) if zI <= zJ else (zJ, zI)
        c, a = colors[kind]
        label = None
        if kind not in legend_done:
            label = {
                "cc": "Confined concrete (edge core)",
                "uc_web": "Unconfined concrete (web core)",
                "uc_cover": "Cover concrete",
            }[kind]
            legend_done.add(kind)
        ax.add_patch(
            Rectangle(
                (ymin, zmin),
                ymax - ymin,
                zmax - zmin,
                facecolor=c,
                edgecolor="none",
                alpha=a,
                label=label,
                zorder=1,
            )
        )

    # Outline + key construction lines (cover + edge boundary).
    ax.add_patch(Rectangle((-pa2, -pa1), 2 * pa2, 2 * pa1, fill=False, edgecolor="#444444", linewidth=1.2, zorder=3))
    # cover boundary
    ax.plot([-pa2 + CSec, pa2 - CSec], [pa1 - CSec, pa1 - CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([-pa2 + CSec, pa2 - CSec], [-pa1 + CSec, -pa1 + CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([-pa2 + CSec, -pa2 + CSec], [-pa1 + CSec, pa1 - CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([pa2 - CSec, pa2 - CSec], [-pa1 + CSec, pa1 - CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    # edge boundary (WCol)
    ax.plot([-pa2 + WCol, -pa2 + WCol], [-pa1 + CSec, pa1 - CSec], color="#D55E00", linewidth=1.0, linestyle=":", zorder=3)
    ax.plot([pa2 - WCol, pa2 - WCol], [-pa1 + CSec, pa1 - CSec], color="#D55E00", linewidth=1.0, linestyle=":", zorder=3)

    # Rebars as points.
    for _name, n, yI, zI, yJ, zJ, dia, kind in rebars:
        ys = _linspace(yI, yJ, n)
        zs = _linspace(zI, zJ, n)
        s = (dia * 1.6) ** 2  # scatter marker area
        label = None
        if kind not in legend_done:
            label = {"sr1": "Longitudinal bars (SR1)", "sr2": "Web bars (SR2)"}[kind]
            legend_done.add(kind)
        ax.scatter(ys, zs, s=s, c=colors[kind], edgecolors="white", linewidths=0.6, zorder=4, label=label)

    ax.set_xlabel("y (mm)")
    ax.set_ylabel("z (mm)")
    ax.set_title(f"Fiber section: W={WSec:.0f}mm, T={TSec:.0f}mm, cover={CSec:.0f}mm, WCol={WCol:.1f}mm")
    ax.grid(True, color="#DDDDDD", linewidth=0.6, alpha=0.7)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False, fontsize=9)

    xm = 0.06 * WSec
    zm = 0.12 * TSec
    ax.set_xlim(-pa2 - xm, pa2 + xm)
    ax.set_ylim(-pa1 - zm, pa1 + zm)

    os.makedirs(os.path.dirname(out_png_path) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_png_path, dpi=220)
    try:
        fig.savefig(os.path.splitext(out_png_path)[0] + ".svg")
    except Exception:
        pass
    plt.close(fig)

def GeneratePeaks(Dmax, DincrStatic=0.01, CycleType="Full", Fact=1):
    """Generate incremental displacements for a target peak displacement.

    Direct translation of LibGeneratePeaks.tcl (procedure GeneratePeaks).
    """
    Disp = 0.0

    iDstep = []
    iDstep.append(Disp)
    iDstep.append(Disp)  # some 0's (same as original)

    Dmax = Dmax * Fact  # scale value

    if Dmax < 0:
        dx = -DincrStatic
    else:
        dx = DincrStatic

    NstepsPeak = int(abs(Dmax) / DincrStatic)

    for _i in range(1, NstepsPeak + 1):
        Disp = Disp + dx
        iDstep.append(Disp)

    if CycleType != "Push":
        for _i in range(1, NstepsPeak + 1):
            Disp = Disp - dx
            iDstep.append(Disp)

        if CycleType != "Half":
            for _i in range(1, NstepsPeak + 1):
                Disp = Disp - dx
                iDstep.append(Disp)

            for _i in range(1, NstepsPeak + 1):
                Disp = Disp + dx
                iDstep.append(Disp)

    return iDstep


def SRCAnalysisStaticParameters(IDctrlNode, IDctrlDOF, Dincr):
    """Static analysis parameters (translated from SRCAnalysisStaticParameters.tcl)."""
    global constraintsTypeStatic, numbererTypeStatic, systemTypeStatic
    global TolStatic, maxNumIterStatic, printFlagStatic, testTypeStatic
    global maxNumIterConvergeStatic, printFlagConvergeStatic, algorithmTypeStatic
    global analysisTypeStatic

    constraintsTypeStatic = "Plain"
    if "RigidDiaphragm" in globals() and globals().get("RigidDiaphragm") == "ON":
        constraintsTypeStatic = "Lagrange"
    ops.constraints(constraintsTypeStatic)

    numbererTypeStatic = "Plain"
    ops.numberer(numbererTypeStatic)

    systemTypeStatic = "BandGeneral"
    ops.system(systemTypeStatic)

    TolStatic = 1.0e-8
    maxNumIterStatic = 10
    printFlagStatic = 0
    testTypeStatic = "NormDispIncr"
    ops.test(testTypeStatic, TolStatic, maxNumIterStatic, printFlagStatic)

    maxNumIterConvergeStatic = 2000
    printFlagConvergeStatic = 0

    algorithmTypeStatic = "Newton"
    ops.algorithm(algorithmTypeStatic)

    ops.integrator("DisplacementControl", IDctrlNode, IDctrlDOF, Dincr)

    analysisTypeStatic = "Static"
    ops.analysis(analysisTypeStatic)




def get_default_params():
    """Single-case parameters """
    return {
        "AxialRatio": 0.278849687292011,
        "fc0": -50.1716415103357,
        "fcd": 23.1,
        "Ec": 48185.6215657724,
        "epsc0": -0.002,
        "EdgeSizeRatio": 0.223547091164147,
        "fyr1": 429.107287059311,
        'Esr1': 188113.925652438,
        "fyr3": 358.763797545241,
        "hoopspacing": 99.2536834913272,
    }

# C30/C40/C50 -> fcd (no minus sign)
FCD_BY_CONCRETE_GRADE = {
    "C30": 14.3,
    "C40": 19.1,
    "C50": 23.1,
}

def load_param_cases_from_excel(excel_path):
    """
    Read multiple cases from Excel.
    Return: list[tuple[dataDir(str), params(dict)]]
    """
    df = pd.read_excel(excel_path)

    cases = []
    for _, row in df.iterrows():
        sample_id = int(row["SampleID"])
        dataDir = f"SampleID-{sample_id}"

        grade = str(row["ConcreteGrade"]).strip().upper()
        if grade not in FCD_BY_CONCRETE_GRADE:
            raise ValueError(f"Unknown ConcreteGrade={grade} for SampleID={sample_id}")

        params = {
            "AxialRatio": float(row["AxialRatio"]),
            "fc0": float(row["fc"]),  # keep sign as in Excel
            "fcd": float(FCD_BY_CONCRETE_GRADE[grade]),
            "Ec": float(row["Ec"]),
            "epsc0": float(row["epsc0"]),
            "EdgeSizeRatio": float(row["EdgeSizeRatio"]),
            "fyr1": float(row["fyZong"]),
            "Esr1": float(row["EsZong"]),
            "fyr3": float(row["fyGu"]),
            "hoopspacing": float(row["hoopspacing"]),
        }
        cases.append((dataDir, params))

    return cases

def redirect_stdout(case_dir):
    sys.stdout = open(os.path.join(case_dir, "stdout.log"), "w", buffering=1, encoding="utf-8")
    sys.stderr = open(os.path.join(case_dir, "stderr.log"), "w", buffering=1, encoding="utf-8")

VERBOSE = False
def log(msg):
    if VERBOSE:
        print(msg, flush=True)

def run_case(params, dataDir):
    # ---- parameters (will be mapped from Excel later) ----
    AxialRatio = float(params["AxialRatio"])
    fc0 = float(params["fc0"])
    fcd = float(params["fcd"])
    Ec = float(params["Ec"])
    epsc0 = float(params["epsc0"])
    EdgeSizeRatio = float(params["EdgeSizeRatio"])
    fyr1 = float(params["fyr1"])
    Esr1 = float(params["Esr1"])
    fyr3 = float(params["fyr3"])
    hoopspacing = float(params["hoopspacing"])

    # ---- build model ----
    ops.wipe()
    ops.model("BasicBuilder", "-ndm", 2, "-ndf", 3)

    # RESULTS_ROOT = "C:\\codefile\\Results"
    RESULTS_ROOT = "Results"
    caseDir = os.path.join(RESULTS_ROOT, dataDir)   # 例如 Results/SampleID-12
    os.makedirs(caseDir, exist_ok=True)

    redirect_stdout(caseDir)
    dataDir = caseDir  # 关键：后面所有 os.path.join(dataDir, xxx) 自动进 Results 目录


    # UNIT & CONSTANT
    # units: mm,N,MPa,sec
    LunitTXT = "mm"
    FunitTXT = "N"
    SunitTXT = "MPa"
    TunitTXT = "sec"
    MunitTXT = "t"
    GunitTXT = "mm/sec^2"
    g = 9800.  # gravity accelaration

    # ----------------------[DATA INPUT]------------------------------------!!


    # -------geometry feature-----------
    LCol = 5200  # 剪力墙高度
    WSec = 1600  # 剪力墙宽度
    TSec = 200  # 剪力墙厚度
    CSec = 20  # 保护层厚度
    WCol = EdgeSizeRatio*WSec

    dSR1 = 18  # set diameter of bars(zongjin)
    dSR2 = 10  # set diameter of bars(fenbu)
    dSR3 = 8  # 箍筋直径

    Esr2 = 2.00E+05  # elastic modulus of steel bar(fenbu)
    fyr2 = 400  # STEEL yield stress (fenbu)

    # Save a clear section layout plot for this case (helps verify fiber/rebar layout).
    try:
        plot_fiber_section(
            os.path.join(dataDir, "Section.png"),
            WSec=WSec,
            TSec=TSec,
            CSec=CSec,
            WCol=WCol,
            dSR1=dSR1,
            dSR2=dSR2,
        )
    except Exception as e:
        print(f"[WARN] Section plotting failed: {e}", flush=True)

    # -------basic material properties-----------
    # set Ec  32500;             # elastic modulus of concrete (unit:MPa)
    # set Ec [expr 4730*sqrt(-$fc0)];     # elastic modulus of concrete (unit:MPa)
    # Esr1 = 2.00E+05  # elastic modulus of steel bar(zongjin)

    # ------------------------[END DATA INPUT]-----------------------------------!!

    Nelem1 = 5  #number of elements
    Nnode1 = Nelem1+1  #number of nodes
    for k in range(int(1), int(Nnode1) + 1):
        ops.node(k, 0.0, (LCol*(k-1))/Nelem1)

    ops.fix(1, 1, 1, 1)  # node 1 fixed      # Fix supports at base of columns

    # MATERIALS ------------------------------------------------------------------------------------------------------------
    # material model ------------------------------
    MatSR1 = 1  # assign a tag number to steel reinforcement material(zongjin)
    MatSR2 = 2  # assign a tag number to steel reinforcement material(fenbu)
    MatUCC = 3  # assign a tag number to unconfined concrete material
    MatCC = 4  # assign a tag number to confined concrete material

    # material model for steel, basic parameter
    Bs = 0.01  # strain-hardening ratio
    R0 = 18.5  # control the transition from elastic to plastic branches
    cR1 = 0.925  # control the transition from elastic to plastic branches
    cR2 = 0.15  # control the transition from elastic to plastic branches

    ops.uniaxialMaterial("Steel02", MatSR1, fyr1, Esr1, Bs, R0, cR1, cR2)  # material model for steel bars(zongjin)
    ops.uniaxialMaterial("Steel02", MatSR2, fyr2, Esr2, Bs, R0, cR1, cR2)  # material model for steel bars(fenbu)

    fc_UC = fc0  # compressive strength of unconfined concrete
    epsc0_UC = epsc0 
    fpcu_UC = 0.2*fc_UC  # cruching strength of nconfined concrete
    epsu_UC = -0.004  # strain at crushing strenth of unconfined concrete
    ft_UC = -0.1 *fc0  # tensile strength of unconfined concrete
    Ets_UC = 0.125*Ec  # tension softening stiffness of unconfined concrete

    pa1 = TSec/2.
    pa2 = WSec/2.
    barArea1 = math.pi*dSR1*dSR1/4  # set area of steel reinforcement(fenbu)
    barArea2 = math.pi*dSR2*dSR2/4  # set area of steel reinforcement(fenbu)
    barArea3 = math.pi*dSR3*dSR3/4  # 单肢箍筋面积

    hooplength = 4*(TSec-2*CSec)+2*(WCol-CSec)  # 箍筋长度
    CoreCArea = (TSec-2*CSec-2*dSR3)*(WCol-CSec-2*dSR3)  # 约束区混凝土面积
    rhos = barArea3*hooplength/(hoopspacing*CoreCArea)  # 约束区混凝土体积配箍率

    K1 = 1+(rhos*fyr3)/(-fc0)  # K of C02
    eps1CU = 0.004+0.9*rhos*fyr3/300  # strain at crushing strenth of CC

    fc_CC = K1*fc0  # compressive strength of confined concrete
    epsc0_CC = K1*epsc0_UC  # peak strain of confined concrete
    fpcu_CC = 0.2*fc_CC  # cruching strength of confined concrete
    epsu_CC = -eps1CU  # strain at crushing strenth of confined concrete
    ft_CC = -0.1 *fc_CC  # tensile strength of confined concrete
    Ets_CC = 0.125*Ec  # tension softening stiffness of confined concrete

    lambda_ = 0.1  #lambda_ usually 0.1
    ops.uniaxialMaterial("Concrete02", MatUCC, fc_UC, epsc0_UC, fpcu_UC, epsu_UC, lambda_, ft_UC, Ets_UC)
    ops.uniaxialMaterial("Concrete02", MatCC, fc_CC, epsc0_CC, fpcu_CC, epsu_CC, lambda_, ft_CC, Ets_CC)

    # uniaxialMaterial Concrete04 $MatUCC  $fc_UC  $ec_UC  $ecu_UC  $E_UC  $ft_UC  $et_UC  $beta;
    # uniaxialMaterial Concrete04 $MatCC  $fc_CC  $ec_CC  $ecu_CC  $E_CC  $ft_CC  $et_CC  $beta;

    # ELEMENT & SECTION ----------------------------------------- TO BE DONE -------------------------------------------------


    ColSecTag = 1  # assign a tag number to the fiber section of column


    ops.section("Fiber", ColSecTag)

    ops.patch("rect", MatCC, 30, 12, -pa2+CSec, -pa1+CSec, -pa2+WCol, pa1-CSec)
    ops.patch("rect", MatCC, 30, 12, pa2-WCol, -pa1+CSec, pa2-CSec, pa1-CSec)
    ops.patch("rect", MatUCC, 60, 8, -pa2+WCol, -pa1+CSec, pa2-WCol, pa1-CSec)
    ops.patch("rect", MatUCC, 60, 2, -pa2, -pa1, pa2, -pa1+CSec)
    ops.patch("rect", MatUCC, 60, 2, -pa2, pa1-CSec, pa2, pa1)
    ops.patch("rect", MatUCC, 2, 8, -pa2, -pa1+CSec, -pa2+CSec, pa1-CSec)
    ops.patch("rect", MatUCC, 2, 8, pa2-CSec, -pa1+CSec, pa2, pa1-CSec)

    ops.layer("straight", MatSR1, 4, barArea1, -pa2+CSec, -pa1+CSec, -pa2+WCol, -pa1+CSec)
    ops.layer("straight", MatSR1, 4, barArea1, -pa2+CSec, pa1-CSec, -pa2+WCol, pa1-CSec)
    ops.layer("straight", MatSR1, 4, barArea1, pa2-WCol, -pa1+CSec, pa2-CSec, -pa1+CSec)
    ops.layer("straight", MatSR1, 4, barArea1, pa2-WCol, pa1-CSec, pa2-CSec, pa1-CSec)

    ops.layer("straight", MatSR2, 6, barArea2, -pa2+WCol, -pa1+CSec, pa2-WCol, -pa1+CSec)
    ops.layer("straight", MatSR2, 6, barArea2, -pa2+WCol, pa1-CSec, pa2-WCol, pa1-CSec)
    # end of fibersection definition


    ColTransfTag = 1  # associate a tag to column transformation
    ops.geomTransf("PDelta", ColTransfTag)

    # element connectivity
    # #element forceBeamColumn $eleTag $iNode $jNode $numIntgrPts $secTag $transfTag <-mass $massDens> <-iter $maxIters $tol> <-integration $intType>
    numIntgrPts = 5
    ColIntTag = 1
    ops.beamIntegration("Lobatto", ColIntTag, ColSecTag, numIntgrPts)
    for k in range(int(1), int(Nelem1) + 1):
        ops.element("dispBeamColumn", k, k, k+1, ColTransfTag, ColIntTag)

    # 3.RECORDER ------------------------------------------------------------------------------------------

    def define_recorders():
        log("recorder")
        ops.recorder("Node", "-file", os.path.join(dataDir, "Dis_Top.txt" ), "-time", "-node", Nnode1, "-dof", 1, 2, 3, "disp")  # displacements of free nodes
        ops.recorder("Node", "-file", os.path.join(dataDir, "Dis_Base.txt" ), "-time", "-node", 1, "-dof", 1, "disp")  # displacements of support nodes
        ops.recorder("Node", "-file", os.path.join(dataDir, "Force_Base.txt" ), "-time", "-node", 1, "-dof", 1, 2, 3, "reaction")  # support reaction

        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain111.txt" ), "-time", "-ele", 1, "section", 1, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain112.txt" ), "-time", "-ele", 1, "section", 2, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain113.txt" ), "-time", "-ele", 1, "section", 3, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain114.txt" ), "-time", "-ele", 1, "section", 4, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain115.txt" ), "-time", "-ele", 1, "section", 5, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain116.txt" ), "-time", "-ele", 1, "section", 1, "fiber", pa2, -pa1, 3, "stressStrain")  #edge concrete for comparision
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain121.txt" ), "-time", "-ele", 2, "section", 1, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain123.txt" ), "-time", "-ele", 2, "section", 3, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain131.txt" ), "-time", "-ele", 3, "section", 1, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain133.txt" ), "-time", "-ele", 3, "section", 3, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain141.txt" ), "-time", "-ele", 4, "section", 1, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain143.txt" ), "-time", "-ele", 4, "section", 3, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain151.txt" ), "-time", "-ele", 5, "section", 1, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain153.txt" ), "-time", "-ele", 5, "section", 3, "fiber", pa2, pa1, 3, "stressStrain")  #edge concrete

        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain211.txt" ), "-time", "-ele", 1, "section", 1, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain212.txt" ), "-time", "-ele", 1, "section", 2, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain213.txt" ), "-time", "-ele", 1, "section", 3, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain214.txt" ), "-time", "-ele", 1, "section", 4, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain215.txt" ), "-time", "-ele", 1, "section", 5, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain221.txt" ), "-time", "-ele", 2, "section", 1, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain223.txt" ), "-time", "-ele", 2, "section", 3, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain231.txt" ), "-time", "-ele", 3, "section", 1, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain233.txt" ), "-time", "-ele", 3, "section", 3, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain241.txt" ), "-time", "-ele", 4, "section", 1, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain243.txt" ), "-time", "-ele", 4, "section", 3, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain251.txt" ), "-time", "-ele", 5, "section", 1, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain253.txt" ), "-time", "-ele", 5, "section", 3, "fiber", pa2-CSec, pa1-CSec, 1, "stressStrain")  #corner steel

        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain311.txt" ), "-time", "-ele", 1, "section", 1, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain312.txt" ), "-time", "-ele", 1, "section", 2, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain313.txt" ), "-time", "-ele", 1, "section", 3, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain314.txt" ), "-time", "-ele", 1, "section", 4, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain315.txt" ), "-time", "-ele", 1, "section", 5, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain321.txt" ), "-time", "-ele", 2, "section", 1, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain323.txt" ), "-time", "-ele", 2, "section", 3, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain331.txt" ), "-time", "-ele", 3, "section", 1, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain333.txt" ), "-time", "-ele", 3, "section", 3, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain341.txt" ), "-time", "-ele", 4, "section", 1, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain343.txt" ), "-time", "-ele", 4, "section", 3, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain351.txt" ), "-time", "-ele", 5, "section", 1, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete
        ops.recorder("Element", "-file", os.path.join(dataDir, "stressstrain353.txt" ), "-time", "-ele", 5, "section", 3, "fiber", pa2-CSec-0.5*dSR1, pa1-CSec-0.5*dSR1, 4, "stressStrain")  #edge of confined concrete


        # ops.recorder("Drift", "-file", os.path.join(dataDir, "Drift.txt" ), "-time", "-iNode", 1, "-jNode", Nnode1, "-dof", 1, "-perpDirn", 2)  # lateral drift
        ops.recorder("Element", "-file", os.path.join(dataDir, "FCol.txt" ), "-time", "-ele", 1, "globalForce")  # element forces -- column
        ops.recorder("Element", "-file", os.path.join(dataDir, "ForceColSec1.txt" ), "-time", "-ele", 1, "section", 1, "force")  # Column section forces, axial and moment, node i
        ops.recorder("Element", "-file", os.path.join(dataDir, "ForceColSec$numIntgrPts.txt" ), "-time", "-ele", 1, "section", numIntgrPts, "force")  # section forces, axial and moment, node j
        ops.recorder("Element", "-file", os.path.join(dataDir, "DefoColSec11.txt" ), "-time", "-ele", 1, "section", 1, "deformation")  # section deformations, axial and curvature
        ops.recorder("Element", "-file", os.path.join(dataDir, "DefoColSec12.txt" ), "-time", "-ele", 1, "section", 2, "deformation")  # section deformations, axial and curvature
        ops.recorder("Element", "-file", os.path.join(dataDir, "DefoColSec13.txt" ), "-time", "-ele", 1, "section", 3, "deformation")  # section deformations, axial and curvature
        ops.recorder("Element", "-file", os.path.join(dataDir, "DefoColSec14.txt" ), "-time", "-ele", 1, "section", 4, "deformation")  # section deformations, axial and curvature
        ops.recorder("Element", "-file", os.path.join(dataDir, "DefoColSec15.txt" ), "-time", "-ele", 1, "section", 5, "deformation")

        log("complete")

    define_recorders()

    def run_gravity():
        global tsLinear, Tol, P
        log("gravity")
        P = AxialRatio*fcd*WSec*TSec  # # 竖向压应力
        log(f"P = {P}")
        tsLinear = 1
        ops.timeSeries("Linear", tsLinear)
        ops.pattern("Plain", 1, tsLinear)
        ops.load(Nnode1, 0.000E+000, -P, 0.000E+000)
        Tol = 1.0e-8  # convergence tolerance for test
        # Gravity-analysis parameters -- load-controlled static analysis
        ops.constraints("Plain")  # how it handles boundary conditions
        ops.numberer("Plain")  # renumber dof's to minimize band-width (optimization), if you want to
        ops.system("BandGeneral")  # how to store and solve the system of equations in the analysis
        ops.test("NormDispIncr", Tol, 6)  # determine if convergence has been achieved at the end of an iteration step
        ops.algorithm("Newton")  # use Newton's solution algorithm: updates tangent stiffness at every iteration
        NstepGravity = 10  # apply gravity in 10 steps
        DGravity = 1./NstepGravity  # first load increment;
        ops.integrator("LoadControl", DGravity)  # determine the next time step for an analysis
        ops.analysis("Static")
        ops.analyze(NstepGravity)  # apply gravity
        # ------------------------------------------------- maintain constant gravity loads and reset time to zero
        ops.loadConst("-time", 0.0)

    run_gravity()

    def run_cyclic():

        # SRC--  Static Reversed-Cyclic Analysis
        # execute this file after you have built the model, and after you apply gravity

        ok = 0
        IDctrlNode = Nnode1
        IDctrlDOF = 1

        # characteristics of cyclic analysis
        iDmax = [float(x) for x in "0.001 0.0015 0.00275 0.0035 0.0045 0.006 0.0075 0.01 0.0125 0.016 0.02 0.025 0.032 0.04 0.05 0.06".split()]
        Dincr = 0.001*(LCol)
        Fact = (LCol)  # scale drift ratio by storey height for displacement cycles
        CycleType = "Full"
        Ncycles = 3  # specify the number of cycles at each peak

        Hload = 1.
        iPushNode = Nnode1
        ops.pattern("Plain", 200, tsLinear)
        for PushNode in (iPushNode if isinstance(iPushNode, (list, tuple)) else [iPushNode]):
            ops.load(PushNode, Hload, 0.0, 0.0)

        # ----------- set up analysis parameters
        SRCAnalysisStaticParameters(IDctrlNode, IDctrlDOF, Dincr)

        # ---------------------------------    perform Static Cyclic Displacements Analysis
        fmt1 = "%s Cyclic analysis: CtrlNode %.3i, dof %.1i, Disp=%.4f %s"  # format for screen/file output of DONE/PROBLEM analysis
        for Dmax in (iDmax if isinstance(iDmax, (list, tuple)) else [iDmax]):
            iDstep = GeneratePeaks(Dmax, Dincr, CycleType, Fact)
            for i in range(int(1), int(Ncycles) + 1):
                zeroD = 0
                D0 = 0.0
                for Dstep in (iDstep if isinstance(iDstep, (list, tuple)) else [iDstep]):
                    D1 = Dstep
                    Dincr = D1 - D0
                    ops.integrator("DisplacementControl", IDctrlNode, IDctrlDOF, Dincr)
                    ops.analysis("Static")
                    ok = ops.analyze(1)
                    if ok != 0:
                        # if analysis fails, we try some other stuff
                        if ok != 0:
                            log("Trying Newton with Initial Tangent ..")
                            ops.test("NormDispIncr", Tol, 2000, 0)
                            ops.algorithm("Newton", "-initial")
                            ok = ops.analyze(1)
                            ops.test(testTypeStatic, TolStatic, maxNumIterStatic, 0)
                            ops.algorithm(algorithmTypeStatic)
                        if ok != 0:
                            log("Trying Broyden ..")
                            ops.algorithm("Broyden", 10)
                            ok = ops.analyze(1)
                            ops.algorithm(algorithmTypeStatic)
                        if ok != 0:
                            log("Trying NewtonWithLineSearch ..")
                            ops.algorithm("NewtonLineSearch", 0.8)
                            ok = ops.analyze(1)
                            ops.algorithm(algorithmTypeStatic)

                        if ok != 0:
                            putout = (fmt1 % ("PROBLEM", IDctrlNode, IDctrlDOF, ops.nodeDisp(IDctrlNode, IDctrlDOF), LunitTXT))
                            log(putout)
                            sys.exit(-1)
                    D0 = D1  # move to next step
        if ok != 0:
            log(fmt1 % ("PROBLEM", IDctrlNode, IDctrlDOF, ops.nodeDisp(IDctrlNode, IDctrlDOF), LunitTXT))
            errorFile = open(os.path.join(dataDir, "ERROR.csv" ), "w")
            errorFile.close()
        else:
            log(fmt1 % ("DONE", IDctrlNode, IDctrlDOF, ops.nodeDisp(IDctrlNode, IDctrlDOF), LunitTXT))
            doneFile = open(os.path.join(dataDir, "DONE.csv" ), "w")
            doneFile.close()

        paramFile = open(os.path.join(dataDir, "ModelParameters.csv" ), "w")
        paramFile.write("Parameter,Value,Unit,Description\n")
        paramFile.write(f"datadir,{dataDir},NA,Data directory\n")
        paramFile.write(f"AxialRatio,{AxialRatio},NA,Axial compression ratio\n")
        paramFile.write(f"AxialLoad,{P*0.001},kN,Axial load\n")
        paramFile.write(f"fc0,{fc0},MPa,Concrete compressive strength\n")
        paramFile.write(f"Ec,{Ec},MPa,Concrete elastic modulus\n")
        paramFile.write(f"fcd,{fcd},MPa,Concrete design strength\n")
        paramFile.write(f"EdgeSizeRatio,{EdgeSizeRatio},NA,Edge element size ratio\n")
        paramFile.write(f"fy_long,{fyr1},MPa,Longitudinal rebar yield strength\n")
        paramFile.write(f"fy_hoop,{fyr3},MPa,Stirrup yield strength\n")
        paramFile.write(f"hoopspacing,{hoopspacing},mm,hoop spacing\n")
        paramFile.write(f"K1,{K1},NA,Confinement effectiveness coefficient\n")
        paramFile.write(f"eps1CU,{eps1CU},NA,Ultimate compressive strain of confined concrete\n")
        paramFile.close()

    run_cyclic()


def _run_case_worker(args):
    """Worker wrapper for multiprocessing."""
    dataDir, params = args
    run_case(params, dataDir)  # keep your original run_case logic unchanged
    return dataDir

def main():
    """
    Usage examples:
    1) 单算例：只指定 dataDir 默认参数
    python ShearWallOpensees.py SampleID-12
    2) 单算例：指定 dataDir 和所有参数
    python ShearWallOpensees.py SampleID-12 AxialRatio fc0 fcd Ec epsc0 EdgeSizeRatio fyr1 Esr1 fyr3 hoopspacing
    3) Excel 批量：跑完整个Excel400 个样本
    python ShearWallOpensees.py AllSamples.xlsx
    4) Excel 批量：只跑前 N 个样本（用于测速/调试）
    python ShearWallOpensees.py AllSamples.xlsx  --n 10
    5) Excel 批量：指定并行进程数 workers
    python ShearWallOpensees.py AllSamples.xlsx --workers 4
    6) Excel 批量：同时限制样本数 + 指定 workers    最常用的测速组合
    python ShearWallOpensees.py AllSamples.xlsx --n 20 --workers 4
    """
    if len(sys.argv) >= 2:
        first = sys.argv[1]
    else:
        first = None

    # parse optional args
    n_limit = None
    workers = max(1, (os.cpu_count() or 2) - 1)

    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--n" and i + 1 < len(sys.argv):
            n_limit = int(sys.argv[i + 1])
            i += 2
        elif sys.argv[i] == "--workers" and i + 1 < len(sys.argv):
            workers = int(sys.argv[i + 1])
            i += 2
        else:
            i += 1

    # If an Excel file is provided -> batch mode
    if first and first.lower().endswith((".xlsx", ".xls")):
        excel_path = first
        cases = load_param_cases_from_excel(excel_path)
        if n_limit is not None:
            cases = cases[:n_limit]

        t0 = time.time()
        ok = 0
        fail = 0

        # multiprocessing for speed
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futures = {ex.submit(_run_case_worker, c): c[0] for c in cases}
            for fut in as_completed(futures):
                dataDir = futures[fut]
                try:
                    fut.result()
                    ok += 1
                except Exception as e:
                    fail += 1
                    print(f"[FAIL] {dataDir}: {e}")

        dt = time.time() - t0
        print(f"[DONE] ok={ok}, fail={fail}, total={len(cases)}, time={dt:.2f}s, workers={workers}")
        return

    # Otherwise -> single-case fallback (keeps your old behavior)
    if first:
        dataDir = first
    else:
        dataDir = "SampleID-1"

    # keep your previous CLI single-case interface
    if len(sys.argv) >= 10:
        params = {
            "AxialRatio": float(sys.argv[2]),
            "fc0": float(sys.argv[3]),
            "fcd": float(sys.argv[4]),
            "Ec": float(sys.argv[5]),
            "epsc0": float(sys.argv[6]),
            "EdgeSizeRatio": float(sys.argv[7]),
            "fyr1": float(sys.argv[8]),
            "Esr1": float(sys.argv[9]),
            "fyr3": float(sys.argv[10]),
            "hoopspacing": float(sys.argv[11]),
        }
    else:
        params = get_default_params()

    run_case(params, dataDir)


if __name__ == "__main__":
    # Important for Windows multiprocessing stability with OpenSeesPy
    mp.freeze_support()
    try:
        mp.set_start_method("spawn", force=True)
    except RuntimeError:
        pass
    main()
