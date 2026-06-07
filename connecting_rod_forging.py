#!/usr/bin/env python3
"""
Connecting Rod Forging Design - AutoCAD DXF Generator
======================================================
Design: Drop forging connecting rod for automotive engine
Material: AISI 4340 Alloy Steel (Forged & Heat Treated)
Process: Closed-die drop forging
Standard: IS 2026 / DIN 7527
"""

import ezdxf
from ezdxf import units
import math

# ====================================================================
# DESIGN PARAMETERS  (all dimensions in mm)
# ====================================================================
# Small end  (piston pin / gudgeon pin end)
SE_OD   = 38.0            # Small end outer diameter
SE_ID   = 22.0            # Piston pin bore diameter
SE_RO   = SE_OD / 2       # = 19 mm
SE_RI   = SE_ID / 2       # = 11 mm

# Big end  (crankshaft journal end)
CC      = 140.0            # Centre-to-centre length
BE_OD   = 72.0            # Big end outer diameter
BE_ID   = 52.0            # Crankpin bore diameter
BE_RO   = BE_OD / 2       # = 36 mm
BE_RI   = BE_ID / 2       # = 26 mm

# Shank (I-beam forged profile)
SW_SE   = 22.0            # Shank width at small-end side
SW_BE   = 28.0            # Shank width at big-end  side
SHW_SE  = SW_SE / 2       # Half-width = 11 mm
SHW_BE  = SW_BE / 2       # Half-width = 14 mm

# I-section cross-section (mid-shank)
IS_FW   = 22.0            # Flange width
IS_FT   = 6.0             # Flange thickness
IS_WH   = 30.0            # Overall section height
IS_WT   = 6.0             # Web thickness

# Cap bolts  (M8 x 2 bolts)
BLT_D   = 8.0             # Bolt hole diameter
BLT_R   = BLT_D / 2
BLT_YO  = 32.0            # Bolt-hole Y-offset from big-end centre
BLT_XO  = 14.0            # Bolt-hole X-offset from big-end axis

# Oil holes
OIL_D   = 5.0             # Oil-passage diameter (small end)

# Forging allowances
DRAFT   = 5.0             # Draft angle  (degrees) – both sides
FILLET  = 3.0             # Min. fillet radius at all internal corners
FLASH_T = 3.0             # Flash thickness at parting line

# ====================================================================
# DRAWING LAYOUT OFFSETS
# ====================================================================
FV_OX, FV_OY   = 30.0,   300.0   # Front view  (main plan view)
SV_OX, SV_OY   = 310.0,  300.0   # Side view
CS_OX, CS_OY   = 310.0,  160.0   # I-section cross-section (A-A)
TB_OX, TB_OY   = 0.0,    0.0     # Title block (bottom-left corner)

TEXT_H  = 3.5   # Standard annotation text height
HEAD_H  = 5.0   # Heading text height


# ====================================================================
# DOCUMENT SETUP
# ====================================================================
def build_doc():
    doc = ezdxf.new("R2010")
    doc.units = units.MM
    doc.header["$INSUNITS"] = 4     # millimetres

    # Linetypes
    if "CENTER" not in doc.linetypes:
        doc.linetypes.new("CENTER",
            dxfattribs={"description": "Center ____ _ ____",
                        "pattern": [1.25, -0.25, 0.25, -0.25]})
    if "DASHED" not in doc.linetypes:
        doc.linetypes.new("DASHED",
            dxfattribs={"description": "Dashed  __  __  __",
                        "pattern": [0.5, -0.25]})
    if "PHANTOM" not in doc.linetypes:
        doc.linetypes.new("PHANTOM",
            dxfattribs={"description": "Phantom __  _  __  _",
                        "pattern": [1.25, -0.25, 0.25, -0.25, 0.25, -0.25]})

    # Layers
    layer_defs = [
        #  name            colour  linetype    lw(1/100 mm)
        ("OUTLINE",        7,   "Continuous",  50),   # 0.50 mm  white/black
        ("CENTERLINE",     1,   "CENTER",      18),   # 0.18 mm  red
        ("HIDDEN",         3,   "DASHED",      18),   # 0.18 mm  green
        ("DIMENSION",      2,   "Continuous",  18),   # 0.18 mm  yellow
        ("HATCH",          6,   "Continuous",  18),   # 0.18 mm  magenta
        ("TEXT",           7,   "Continuous",  18),   # 0.18 mm  white
        ("PARTING_LINE",   5,   "Continuous",  35),   # 0.35 mm  blue
        ("TITLE_BLOCK",    7,   "Continuous",  50),   # 0.50 mm  white
        ("NOTES",          2,   "Continuous",  18),   # 0.18 mm  yellow
    ]
    for name, color, ltype, lw in layer_defs:
        if name not in doc.layers:
            doc.layers.new(name, dxfattribs={
                "color": color, "linetype": ltype, "lineweight": lw
            })

    # Text style
    if "ENGR" not in doc.styles:
        doc.styles.new("ENGR", dxfattribs={"font": "simplex.shx", "height": 0})

    return doc


# ====================================================================
# HELPER: attribute shortcuts
# ====================================================================
def OL():  return {"layer": "OUTLINE"}
def CL():  return {"layer": "CENTERLINE"}
def HL():  return {"layer": "HIDDEN"}
def DL():  return {"layer": "DIMENSION"}
def PL():  return {"layer": "PARTING_LINE"}
def TL():  return {"layer": "TEXT"}
def NL():  return {"layer": "NOTES"}


def add_text(msp, txt, x, y, h=TEXT_H, layer="TEXT"):
    msp.add_text(txt, dxfattribs={"layer": layer, "height": h, "insert": (x, y)})


def leader(msp, x1, y1, x2, y2, label, lh=TEXT_H):
    """Simple leader line with text."""
    msp.add_line((x1, y1), (x2, y2), dxfattribs=DL())
    tx = x2 + 2 if x2 >= x1 else x2 - len(label) * lh * 0.55 - 2
    msp.add_text(label, dxfattribs={"layer": "DIMENSION", "height": lh,
                                    "insert": (tx, y2 - lh * 0.4)})


def dim_horiz(msp, x1, x2, y_dim, y_ref, label, tick=4):
    """Horizontal dimension line between (x1,y_ref) and (x2,y_ref)."""
    # Extension lines
    for xv in (x1, x2):
        y0 = y_ref + (tick if y_dim > y_ref else -tick)
        msp.add_line((xv, y_ref), (xv, y_dim + (2 if y_dim > y_ref else -2)),
                     dxfattribs=DL())
    # Dimension line
    msp.add_line((x1, y_dim), (x2, y_dim), dxfattribs=DL())
    # Arrows (filled look via two lines)
    al = 3.0
    for xv, sign in ((x1, +1), (x2, -1)):
        msp.add_line((xv, y_dim), (xv + sign * al, y_dim + 1.2), dxfattribs=DL())
        msp.add_line((xv, y_dim), (xv + sign * al, y_dim - 1.2), dxfattribs=DL())
    # Label
    mx = (x1 + x2) / 2
    msp.add_text(label, dxfattribs={"layer": "DIMENSION", "height": TEXT_H,
                                    "insert": (mx - len(label) * TEXT_H * 0.28,
                                               y_dim + 1.5 if y_dim > y_ref else y_dim - TEXT_H - 1)})


def dim_vert(msp, y1, y2, x_dim, x_ref, label, tick=4):
    """Vertical dimension line."""
    for yv in (y1, y2):
        msp.add_line((x_ref, yv), (x_dim - (2 if x_dim < x_ref else -2), yv),
                     dxfattribs=DL())
    msp.add_line((x_dim, y1), (x_dim, y2), dxfattribs=DL())
    al = 3.0
    for yv, sign in ((y1, +1), (y2, -1)):
        msp.add_line((x_dim, yv), (x_dim + 1.2, yv + sign * al), dxfattribs=DL())
        msp.add_line((x_dim, yv), (x_dim - 1.2, yv + sign * al), dxfattribs=DL())
    my = (y1 + y2) / 2
    msp.add_text(label, dxfattribs={"layer": "DIMENSION", "height": TEXT_H,
                                    "insert": (x_dim - len(label) * TEXT_H * 0.55 - 2
                                               if x_dim < x_ref else x_dim + 2,
                                               my - TEXT_H * 0.4)})


# ====================================================================
# VIEW 1 – FRONT VIEW  (plan/top view at parting line)
# ====================================================================
def draw_front_view(msp):
    ox, oy = FV_OX, FV_OY

    # ── centres ──────────────────────────────────────────────────────
    se_cx, se_cy = ox,      oy        # small-end centre
    be_cx, be_cy = ox + CC, oy        # big-end centre

    # ── centerlines ──────────────────────────────────────────────────
    msp.add_line((se_cx - 28, oy),     (be_cx + 58, oy),          dxfattribs=CL())
    msp.add_line((se_cx,      oy - 30), (se_cx, oy + 30),          dxfattribs=CL())
    msp.add_line((be_cx,      oy - BE_RO - 22), (be_cx, oy + BE_RO + 22), dxfattribs=CL())

    # ── shank tangent geometry ────────────────────────────────────────
    # Where shank meets the small-end circle
    se_ang  = math.asin(SHW_SE / SE_RO)          # ≈ 35.4°
    se_sx   = SE_RO * math.cos(se_ang)            # x on SE circle
    se_up   = (se_cx + se_sx, oy + SHW_SE)
    se_dn   = (se_cx + se_sx, oy - SHW_SE)
    se_adeg = math.degrees(se_ang)                # ≈ 35.4°

    # Where shank meets the big-end circle
    be_ang  = math.asin(SHW_BE / BE_RO)           # ≈ 22.9°
    be_sx   = CC - BE_RO * math.cos(be_ang)       # x on BE circle (left side)
    be_up   = (ox + be_sx, oy + SHW_BE)
    be_dn   = (ox + be_sx, oy - SHW_BE)
    be_adeg = math.degrees(be_ang)                # ≈ 22.9°

    # ── small-end outer arc (left wrap + top + bottom) ───────────────
    # CCW from se_adeg → 180° → (360-se_adeg)
    msp.add_arc((se_cx, se_cy), SE_RO,
                se_adeg, 360 - se_adeg, dxfattribs=OL())

    # ── big-end outer arc (right wrap through 0°) ────────────────────
    be_ua = 180 - be_adeg   # ≈ 157.1°  (upper shank tangent angle)
    be_da = 180 + be_adeg   # ≈ 202.9°  (lower shank tangent angle)
    # CCW from 202.9° → 270° → 0° → 90° → 157.1°  (right-hand arc)
    msp.add_arc((be_cx, be_cy), BE_RO,
                be_da, be_ua, dxfattribs=OL())

    # ── shank side lines ─────────────────────────────────────────────
    msp.add_line(se_up, be_up, dxfattribs=OL())
    msp.add_line(se_dn, be_dn, dxfattribs=OL())

    # ── bores (hidden lines) ─────────────────────────────────────────
    msp.add_circle((se_cx, se_cy), SE_RI, dxfattribs=HL())
    msp.add_circle((be_cx, be_cy), BE_RI, dxfattribs=HL())

    # ── oil hole (small end) ─────────────────────────────────────────
    msp.add_circle((se_cx, se_cy), OIL_D / 2, dxfattribs=HL())

    # ── big-end cap split (parting / joint face) ─────────────────────
    cap_x0 = be_cx - BE_RO - 10
    cap_x1 = be_cx + BE_RO + 10
    # Two thin lines representing the 3 mm flash gap at parting plane
    msp.add_line((cap_x0, oy + FLASH_T / 2), (cap_x1, oy + FLASH_T / 2), dxfattribs=PL())
    msp.add_line((cap_x0, oy - FLASH_T / 2), (cap_x1, oy - FLASH_T / 2), dxfattribs=PL())
    # Parting line label
    add_text(msp, "PARTING LINE", cap_x1 + 2, oy - TEXT_H * 0.4, layer="PARTING_LINE")

    # ── cap bolt holes (M8) ──────────────────────────────────────────
    for bx_off in (-BLT_XO, +BLT_XO):
        for by_off in (-BLT_YO, +BLT_YO):
            bx = be_cx + bx_off
            by = oy + by_off
            msp.add_circle((bx, by), BLT_R, dxfattribs=HL())
            # Bolt-hole centrelines
            msp.add_line((bx - 8, by), (bx + 8, by), dxfattribs=CL())
            msp.add_line((bx, by - 8), (bx, by + 8), dxfattribs=CL())

    # ── fillet indicators at shank-to-end junctions ──────────────────
    # Small arcs showing R3 fillets at shank corners
    for pt, start_a, end_a in [
        (se_up, 270, 360),
        (se_dn, 0, 90),
    ]:
        fil_cx = pt[0]
        fil_cy = pt[1] + (-FILLET if pt[1] > oy else FILLET)
        msp.add_arc((fil_cx, fil_cy), FILLET, start_a, end_a, dxfattribs=OL())

    # ── section cut line A-A (at mid-shank) ──────────────────────────
    cut_x = ox + CC * 0.52
    cut_y_top = oy + SHW_SE + 20
    cut_y_bot = oy - SHW_SE - 20
    msp.add_line((cut_x, cut_y_top), (cut_x, cut_y_bot), dxfattribs={"layer": "PHANTOM"})
    add_text(msp, "A", cut_x - 2, cut_y_top + 2, h=5.0, layer="TEXT")
    add_text(msp, "A", cut_x - 2, cut_y_bot - 8, h=5.0, layer="TEXT")

    # ── view label ───────────────────────────────────────────────────
    add_text(msp, "FRONT VIEW  (AT PARTING PLANE)", ox - 20, oy - SE_RO - 30, h=HEAD_H)

    return se_up, se_dn, be_up, be_dn


# ====================================================================
# VIEW 2 – SIDE VIEW  (elevation)
# ====================================================================
def draw_side_view(msp):
    ox, oy = SV_OX, SV_OY

    SEW = 20.0          # Small-end width in side view
    BEW = 26.0          # Big-end width in side view
    SD  = IS_WH         # Shank depth (= I-section height)
    FT  = IS_FT         # Flange thickness

    se_cx = ox
    be_cx = ox + CC

    # Horizontal centreline
    msp.add_line((se_cx - 18, oy), (be_cx + 22, oy), dxfattribs=CL())

    # ── small-end boss (rectangle) ───────────────────────────────────
    msp.add_lwpolyline([
        (se_cx - SEW/2, oy + SE_RO),
        (se_cx + SEW/2, oy + SE_RO),
        (se_cx + SEW/2, oy - SE_RO),
        (se_cx - SEW/2, oy - SE_RO),
    ], close=True, dxfattribs=OL())
    # Bore hidden line
    msp.add_line((se_cx - SEW/2, oy + SE_RI), (se_cx + SEW/2, oy + SE_RI), dxfattribs=HL())
    msp.add_line((se_cx - SEW/2, oy - SE_RI), (se_cx + SEW/2, oy - SE_RI), dxfattribs=HL())

    # ── big-end boss (rectangle) ─────────────────────────────────────
    msp.add_lwpolyline([
        (be_cx - BEW/2, oy + BE_RO),
        (be_cx + BEW/2, oy + BE_RO),
        (be_cx + BEW/2, oy - BE_RO),
        (be_cx - BEW/2, oy - BE_RO),
    ], close=True, dxfattribs=OL())
    # Cap parting line (horizontal, at centreline)
    msp.add_line((be_cx - BEW/2 - 4, oy), (be_cx + BEW/2 + 4, oy), dxfattribs=PL())
    # Bore hidden lines
    msp.add_line((be_cx - BEW/2, oy + BE_RI), (be_cx + BEW/2, oy + BE_RI), dxfattribs=HL())
    msp.add_line((be_cx - BEW/2, oy - BE_RI), (be_cx + BEW/2, oy - BE_RI), dxfattribs=HL())

    # ── I-beam shank (tapered in side elevation) ──────────────────────
    ss = se_cx + SEW/2     # shank start x
    se = be_cx - BEW/2     # shank end x
    # The shank tapers slightly from SE to BE
    # Top-flange top edge
    msp.add_line((ss, oy + SD/2),       (se, oy + SD/2 + 2),     dxfattribs=OL())
    # Top-flange bottom edge (inner)
    msp.add_line((ss, oy + SD/2 - FT),  (se, oy + SD/2 + 2 - FT), dxfattribs=OL())
    # Bottom-flange bottom edge
    msp.add_line((ss, oy - SD/2),       (se, oy - SD/2 - 2),     dxfattribs=OL())
    # Bottom-flange top edge (inner)
    msp.add_line((ss, oy - SD/2 + FT),  (se, oy - SD/2 - 2 + FT), dxfattribs=OL())
    # Connect flanges to end bosses
    msp.add_line((ss, oy + SE_RO), (ss, oy + SD/2),             dxfattribs=OL())
    msp.add_line((ss, oy - SE_RO), (ss, oy - SD/2),             dxfattribs=OL())
    msp.add_line((se, oy + BE_RO), (se, oy + SD/2 + 2),         dxfattribs=OL())
    msp.add_line((se, oy - BE_RO), (se, oy - SD/2 - 2),         dxfattribs=OL())

    # ── view label ───────────────────────────────────────────────────
    add_text(msp, "SIDE VIEW", ox - 10, oy - BE_RO - 20, h=HEAD_H)


# ====================================================================
# VIEW 3 – CROSS-SECTION  A-A  (I-beam at mid-shank)
# ====================================================================
def draw_section(msp):
    ox, oy = CS_OX, CS_OY
    FW = IS_FW; FT = IS_FT; WH = IS_WH; WT = IS_WT

    # I-section outline
    pts = [
        (ox - FW/2,  oy - WH/2),
        (ox + FW/2,  oy - WH/2),
        (ox + FW/2,  oy - WH/2 + FT),
        (ox + WT/2,  oy - WH/2 + FT),
        (ox + WT/2,  oy + WH/2 - FT),
        (ox + FW/2,  oy + WH/2 - FT),
        (ox + FW/2,  oy + WH/2),
        (ox - FW/2,  oy + WH/2),
        (ox - FW/2,  oy + WH/2 - FT),
        (ox - WT/2,  oy + WH/2 - FT),
        (ox - WT/2,  oy - WH/2 + FT),
        (ox - FW/2,  oy - WH/2 + FT),
    ]
    msp.add_lwpolyline(pts, close=True, dxfattribs=OL())

    # Hatch (section fill with cross lines)
    for y_hatch in [oy - WH/2 + 3, oy - WH/2 + 9,
                    oy + WH/2 - 3, oy + WH/2 - 9]:
        msp.add_line((ox - FW/2, y_hatch), (ox + FW/2, y_hatch),
                     dxfattribs={"layer": "HATCH"})
    for y_hatch in [oy - (WH/2 - FT) + 3, oy - 3, oy + 3,
                    oy + (WH/2 - FT) - 3]:
        msp.add_line((ox - WT/2, y_hatch), (ox + WT/2, y_hatch),
                     dxfattribs={"layer": "HATCH"})

    # Centrelines
    msp.add_line((ox - FW/2 - 8, oy),      (ox + FW/2 + 8, oy),      dxfattribs=CL())
    msp.add_line((ox,  oy - WH/2 - 8),     (ox, oy + WH/2 + 8),      dxfattribs=CL())

    # Dimensions for I-section
    dim_horiz(msp, ox - FW/2, ox + FW/2, oy - WH/2 - 14, oy - WH/2,
              f"Flange W = {FW}")
    dim_horiz(msp, ox - WT/2, ox + WT/2, oy + 10,         0,
              f"Web t = {WT}")
    dim_vert(msp,  oy - WH/2, oy + WH/2,  ox - FW/2 - 16, ox - FW/2,
             f"H = {WH}")
    dim_vert(msp,  oy - WH/2, oy - WH/2 + FT, ox + FW/2 + 14, ox + FW/2,
             f"FT={FT}")

    # Label
    add_text(msp, "SECTION  A - A", ox - 22, oy - WH/2 - 28, h=HEAD_H)
    add_text(msp, "(I-BEAM SHANK - MID LENGTH)",  ox - 28, oy - WH/2 - 36)


# ====================================================================
# DIMENSIONS FOR FRONT VIEW
# ====================================================================
def draw_front_view_dims(msp):
    ox, oy = FV_OX, FV_OY
    se_cx, se_cy = ox, oy
    be_cx, be_cy = ox + CC, oy

    # Centre-to-centre length
    dim_horiz(msp, se_cx, be_cx, oy + BE_RO + 32, oy,
              f"C - C  =  {CC:.0f}  mm", tick=5)

    # Small end OD – leader at 135°
    ang = math.radians(135)
    msp.add_line((se_cx, se_cy),
                 (se_cx + (SE_RO + 18) * math.cos(ang),
                  se_cy + (SE_RO + 18) * math.sin(ang)),
                 dxfattribs=DL())
    add_text(msp, f"Ø{SE_OD:.0f}",
             se_cx + (SE_RO + 20) * math.cos(ang),
             se_cy + (SE_RO + 20) * math.sin(ang) - 2, layer="DIMENSION")

    # Small end bore – leader at 60°
    ang = math.radians(60)
    msp.add_line((se_cx, se_cy),
                 (se_cx + (SE_RI + 20) * math.cos(ang),
                  se_cy + (SE_RI + 20) * math.sin(ang)),
                 dxfattribs=DL())
    add_text(msp, f"Ø{SE_ID:.0f}  BORE",
             se_cx + (SE_RI + 22) * math.cos(ang),
             se_cy + (SE_RI + 22) * math.sin(ang), layer="DIMENSION")

    # Big end OD – leader at 45°
    ang = math.radians(45)
    msp.add_line((be_cx, be_cy),
                 (be_cx + (BE_RO + 18) * math.cos(ang),
                  be_cy + (BE_RO + 18) * math.sin(ang)),
                 dxfattribs=DL())
    add_text(msp, f"Ø{BE_OD:.0f}",
             be_cx + (BE_RO + 20) * math.cos(ang),
             be_cy + (BE_RO + 20) * math.sin(ang) - 2, layer="DIMENSION")

    # Big end bore – leader at 120°
    ang = math.radians(120)
    msp.add_line((be_cx, be_cy),
                 (be_cx + (BE_RI + 18) * math.cos(ang),
                  be_cy + (BE_RI + 18) * math.sin(ang)),
                 dxfattribs=DL())
    add_text(msp, f"Ø{BE_ID:.0f}  BORE",
             be_cx + (BE_RI + 20) * math.cos(ang) - 14,
             be_cy + (BE_RI + 20) * math.sin(ang), layer="DIMENSION")

    # Shank width at small end
    shw_x = ox + CC * 0.3
    shw_y = oy + SHW_SE + (SHW_BE - SHW_SE) * 0.3     # interpolate width
    dim_vert(msp, oy - shw_y + oy, shw_y, ox + CC * 0.3 - 18, ox + CC * 0.3,
             f"W={SW_SE:.0f}")

    # Bolt-hole callout
    leader(msp, be_cx + BLT_XO, oy + BLT_YO,
           be_cx + BE_RO + 12, oy + BLT_YO + 8,
           f"2× M{int(BLT_D)} CAP BOLT HOLES")


# ====================================================================
# FORGING NOTES
# ====================================================================
def draw_notes(msp):
    nx, ny = FV_OX, FV_OY - SE_RO - 55

    notes = [
        ("FORGING NOTES:", True),
        (f"1. Material        : AISI 4340 Alloy Steel (normalised + tempered)", False),
        (f"2. Process         : Closed-die Drop Forging", False),
        (f"3. Draft angle     : {DRAFT}° on all vertical faces (unless noted)", False),
        (f"4. Fillet radius   : R{FILLET} min. at all internal corners", False),
        (f"5. Flash thickness : {FLASH_T} mm at parting line", False),
        (f"6. Forging toler.  : ±0.5 mm (IS 2026 / DIN 7527 Grade F)", False),
        (f"7. Machining allow.: 3 mm on bores, 2 mm on faces", False),
        (f"8. Parting plane   : Through horizontal centreline of big end", False),
        (f"9. Heat treatment  : Quench & Temper – 900 MPa min. UTS", False),
        (f"10. Surface finish : 3.2 μm Ra on machined bores", False),
    ]

    for i, (line, is_head) in enumerate(notes):
        h = HEAD_H if is_head else TEXT_H
        add_text(msp, line, nx, ny - i * (TEXT_H + 2.5), h=h, layer="NOTES")


# ====================================================================
# TITLE BLOCK
# ====================================================================
def draw_title_block(msp):
    tx, ty = TB_OX, TB_OY
    W, H = 420.0, 60.0     # A3-style title block

    # Outer border
    msp.add_lwpolyline([
        (tx, ty), (tx + W, ty), (tx + W, ty + H), (tx, ty + H)
    ], close=True, dxfattribs={"layer": "TITLE_BLOCK", "lineweight": 70})

    # Vertical dividers
    dividers = [140, 260, 340]
    for xv in dividers:
        msp.add_line((tx + xv, ty), (tx + xv, ty + H),
                     dxfattribs={"layer": "TITLE_BLOCK"})

    # Horizontal dividers within cells
    for xv in [(tx, tx+140), (tx+140, tx+260), (tx+260, tx+340), (tx+340, tx+W)]:
        msp.add_line((xv[0], ty + H/2), (xv[1], ty + H/2),
                     dxfattribs={"layer": "TITLE_BLOCK"})

    # Content
    entries = [
        # Cell 1 (left)
        (tx + 5,  ty + H - 12,  "TITLE:",              TEXT_H, "TITLE_BLOCK"),
        (tx + 5,  ty + H - 22,  "CONNECTING ROD",      6.0,    "TEXT"),
        (tx + 5,  ty + H - 32,  "(FORGING DESIGN)",    TEXT_H, "TEXT"),
        (tx + 5,  ty + H*0.5 - 10, "COMPONENT:",       TEXT_H, "TITLE_BLOCK"),
        (tx + 5,  ty + H*0.5 - 20, "Engine Con-Rod",   TEXT_H, "TEXT"),
        # Cell 2
        (tx+145,  ty + H - 10,  "MATERIAL:",           TEXT_H, "TITLE_BLOCK"),
        (tx+145,  ty + H - 20,  "AISI 4340 Steel",     TEXT_H, "TEXT"),
        (tx+145,  ty + H - 28,  "(Forged & H.T.)",     TEXT_H, "TEXT"),
        (tx+145,  ty + H*0.5-10,"PROCESS:",            TEXT_H, "TITLE_BLOCK"),
        (tx+145,  ty + H*0.5-20,"Closed-die Forging",  TEXT_H, "TEXT"),
        # Cell 3
        (tx+265,  ty + H - 10,  "SCALE:",              TEXT_H, "TITLE_BLOCK"),
        (tx+265,  ty + H - 20,  "1 : 1",               TEXT_H, "TEXT"),
        (tx+265,  ty + H*0.5-10,"UNITS:",              TEXT_H, "TITLE_BLOCK"),
        (tx+265,  ty + H*0.5-20,"mm",                  TEXT_H, "TEXT"),
        # Cell 4 (right)
        (tx+345,  ty + H - 10,  "DRG. NO.:",           TEXT_H, "TITLE_BLOCK"),
        (tx+345,  ty + H - 20,  "CR-FRG-001",          TEXT_H, "TEXT"),
        (tx+345,  ty + H*0.5-10,"SHEET:",              TEXT_H, "TITLE_BLOCK"),
        (tx+345,  ty + H*0.5-20,"1 / 1",               TEXT_H, "TEXT"),
        (tx+345,  ty + H - 38,  "DATE: 2026-06-07",    TEXT_H, "TEXT"),
    ]
    for (x, y, txt, h, layer) in entries:
        add_text(msp, txt, x, y, h=h, layer=layer)


# ====================================================================
# DRAWING BORDER  (A2 sheet: 594 × 420 mm)
# ====================================================================
def draw_border(msp):
    msp.add_lwpolyline(
        [(10, 10), (584, 10), (584, 410), (10, 410)],
        close=True,
        dxfattribs={"layer": "TITLE_BLOCK", "lineweight": 100}
    )
    add_text(msp,
             "CONNECTING ROD – FORGING DESIGN DRAWING  |  AISI 4340 STEEL  |  CLOSED-DIE DROP FORGING",
             12, 12, h=3.0, layer="TITLE_BLOCK")


# ====================================================================
# MAIN
# ====================================================================
def main():
    doc = build_doc()
    msp = doc.modelspace()

    # Linetypes must exist for PHANTOM layer (used for section cut line)
    if "PHANTOM" not in doc.linetypes:
        doc.linetypes.new("PHANTOM",
            dxfattribs={"description": "Phantom",
                        "pattern": [1.25, -0.25, 0.25, -0.25, 0.25, -0.25]})
    if "PHANTOM" not in doc.layers:
        doc.layers.new("PHANTOM",
            dxfattribs={"color": 4, "linetype": "PHANTOM", "lineweight": 18})

    print("Drawing front view ...")
    draw_front_view(msp)

    print("Drawing front view dimensions ...")
    draw_front_view_dims(msp)

    print("Drawing side view ...")
    draw_side_view(msp)

    print("Drawing cross-section A-A ...")
    draw_section(msp)

    print("Adding forging notes ...")
    draw_notes(msp)

    print("Adding title block ...")
    draw_title_block(msp)
    draw_border(msp)

    out = "connecting_rod_forging.dxf"
    doc.saveas(out)
    print(f"\n✔  Saved: {out}")
    print(f"   Open in AutoCAD / LibreCAD / DraftSight and type ZOOM → E to fit the view.")


if __name__ == "__main__":
    main()
