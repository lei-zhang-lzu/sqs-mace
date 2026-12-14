"""Figures 2-7 of Wolff-Goodrich 2015, for the hafnate fluorite SQS.

The paper's seven figures have seven jobs. Figure 1 is the conventional
cell (already drawn). The others need an energy:

  2  running average of relaxed random cells versus sample count and size
  3  where the SQS mixing enthalpy sits in the 3x3x3 random histogram
  4  absolute error of the small SQS and the large SQS against that mean
  5  unrelaxed and relaxed coordinates on the same cell
  6  pair-correlation error of the two SQS after relaxation
  7  radial distribution functions after relaxation

Energy model: rigid-ion Buckingham plus Ewald Coulomb, formal charges.
Short-range O-O, Y-O, Lu-O and Gd-O are the Minervini, Grimes and
Sickafus parameters (J. Am. Ceram. Soc. 83, 1873, 2000). O-O and Y-O
are the same numbers as Wolff-Goodrich Table 1. Cation-cation short
range is zero, as in that paper. Hf-O is the HfO2 fit of Araujo et al.,
Crystals 8, 123 (2018); that fit used a different O-O potential, so the
absolute energy is not a GULP reproduction. Oxygen is not a core-shell
ion here. Every configuration of one composition uses this same model.

Does not call MACE and does not write energies.json.

    python scripts/a2b2o7_hafnate_wolff_figs.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from ase import Atoms
from ase.optimize import FIRE
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parent.parent
CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff"
SQS_324 = CIF_DIR / "LaSmGdYLu_3p2_fragYLu_fluorite_init.cif"
A_CONV = 15.89329821 / 3.0
KE = 14.399645478425
# (A eV, rho A, C eV A^6). Cation-cation pairs are absent on purpose.
BUCK = {
    ("O", "O"): (9547.96, 0.2192, 32.0),
    ("Y", "O"): (1766.40, 0.33849, 19.43),
    ("Lu", "O"): (1618.80, 0.33849, 19.27),
    ("Gd", "O"): (1885.75, 0.3399, 20.34),
    ("La", "O"): (2088.79, 0.3460, 23.25),
    ("Sm", "O"): (1944.44, 0.3414, 21.49),
    ("Hf", "O"): (1413.54, 0.3509, 0.0),
}
CHARGE = {
    "O": -2.0, "Hf": 4.0, "Y": 3.0, "Lu": 3.0, "Gd": 3.0, "La": 3.0, "Sm": 3.0,
}
TYPE_ID = {"O": 0, "Hf": 1, "Y": 2, "Lu": 3, "Gd": 4, "La": 5, "Sm": 6}
N_TYPE = 7
R_CORE = 1.15
K_WALL = 8000.0
EV_TO_KJ = 96.4853321
# Random samples per cubic repeat. Smaller than the paper's 500; the
# running-average plot is what shows whether that is enough.
N_RANDOM = {2: 48, 3: 32, 4: 16, 5: 12}
N_ENDMEMBER = 16


def buck_tables():
    a = np.zeros((N_TYPE, N_TYPE))
    rho = np.ones((N_TYPE, N_TYPE))
    c6 = np.zeros((N_TYPE, N_TYPE))
    names = {v: k for k, v in TYPE_ID.items()}
    for i in range(N_TYPE):
        for j in range(N_TYPE):
            key = tuple(sorted((names[i], names[j])))
            if key in BUCK:
                a[i, j], rho[i, j], c6[i, j] = BUCK[key]
    return a, rho, c6


A_TAB, RHO_TAB, C_TAB = buck_tables()


def compile_energy():
    import numba

    a_tab = A_TAB
    rho_tab = RHO_TAB
    c_tab = C_TAB

    @numba.njit(cache=True)
    def energy_forces(pos, charge, tid, length):
        n = pos.shape[0]
        force = np.zeros((n, 3))
        energy = 0.0
        rcut = min(9.0, 0.49 * length)
        alpha = 2.9 / rcut
        kmax = max(4, int(np.ceil(3.2 * alpha * length / (2.0 * np.pi))))
        # Real space, minimum image. Cutoff is below half the box.
        for i in range(n - 1):
            qi = charge[i]
            ti = tid[i]
            for j in range(i + 1, n):
                dx = pos[j, 0] - pos[i, 0]
                dy = pos[j, 1] - pos[i, 1]
                dz = pos[j, 2] - pos[i, 2]
                dx -= length * np.round(dx / length)
                dy -= length * np.round(dy / length)
                dz -= length * np.round(dz / length)
                r2 = dx * dx + dy * dy + dz * dz
                r = np.sqrt(r2)
                if r >= rcut or r < 1e-8:
                    continue
                qij = qi * charge[j]
                ar = alpha * r
                erfc = math_erfc(ar)
                expa = np.exp(-ar * ar)
                energy += KE * qij * erfc / r
                d_coul = KE * qij * (
                    -erfc / r2 - (2.0 * alpha / np.sqrt(np.pi)) * expa / r
                )
                d_short = 0.0
                aval = a_tab[ti, tid[j]]
                if aval > 0.0:
                    rho = rho_tab[ti, tid[j]]
                    c6 = c_tab[ti, tid[j]]
                    if r >= R_CORE:
                        expb = np.exp(-r / rho)
                        energy += aval * expb - c6 / r2 / r2 / r2
                        d_short = -aval / rho * expb + 6.0 * c6 / (r2 * r2 * r2 * r)
                    else:
                        expb = np.exp(-R_CORE / rho)
                        vb = aval * expb - c6 / R_CORE ** 6
                        db = -aval / rho * expb + 6.0 * c6 / R_CORE ** 7
                        gap = R_CORE - r
                        energy += vb + db * (r - R_CORE) + 0.5 * K_WALL * gap * gap
                        d_short = db - K_WALL * gap
                d_total = d_coul + d_short
                fx = d_total * dx / r
                fy = d_total * dy / r
                fz = d_total * dz / r
                force[i, 0] += fx
                force[i, 1] += fy
                force[i, 2] += fz
                force[j, 0] -= fx
                force[j, 1] -= fy
                force[j, 2] -= fz
        energy -= KE * (alpha / np.sqrt(np.pi)) * np.sum(charge * charge)
        # Reciprocal space.
        pref = KE * 2.0 * np.pi / (length ** 3)
        fpref = KE * 4.0 * np.pi / (length ** 3)
        twopi = 2.0 * np.pi / length
        for kx in range(-kmax, kmax + 1):
            for ky in range(-kmax, kmax + 1):
                for kz in range(-kmax, kmax + 1):
                    if kx == 0 and ky == 0 and kz == 0:
                        continue
                    gk0 = twopi * kx
                    gk1 = twopi * ky
                    gk2 = twopi * kz
                    k2 = gk0 * gk0 + gk1 * gk1 + gk2 * gk2
                    coeff = np.exp(-k2 / (4.0 * alpha * alpha)) / k2
                    sre = 0.0
                    sim = 0.0
                    phase = gk0 * pos[:, 0] + gk1 * pos[:, 1] + gk2 * pos[:, 2]
                    for i in range(n):
                        sre += charge[i] * np.cos(phase[i])
                        sim += charge[i] * np.sin(phase[i])
                    energy += pref * coeff * (sre * sre + sim * sim)
                    scale = fpref * coeff
                    for i in range(n):
                        cph = np.cos(phase[i])
                        sph = np.sin(phase[i])
                        im = sim * cph - sre * sph
                        force[i, 0] += -scale * charge[i] * gk0 * im
                        force[i, 1] += -scale * charge[i] * gk1 * im
                        force[i, 2] += -scale * charge[i] * gk2 * im
        return energy, force

    @numba.njit(cache=True)
    def math_erfc(x):
        return math.erfc(x)

    import math
    return energy_forces


import math  # noqa: E402  (numba needs math.erfc inside njit via the global)


def build_energy():
    """Compile after math is imported. erfc is called as math.erfc in njit."""
    import numba

    a_tab = A_TAB.copy()
    rho_tab = RHO_TAB.copy()
    c_tab = C_TAB.copy()

    @numba.njit(cache=False)
    def energy_forces(pos, charge, tid, length):
        n = pos.shape[0]
        force = np.zeros((n, 3))
        energy = 0.0
        # Same real-space cutoff for every cell size. Images cover boxes
        # smaller than twice the cutoff.
        rcut = 9.0
        alpha = 0.32
        kmax = int(np.ceil(3.3 * alpha * length / (2.0 * np.pi)))
        if kmax < 3:
            kmax = 3
        if kmax > 8:
            kmax = 8
        nimg = int(rcut / length) + 1
        for i in range(n):
            qi = charge[i]
            ti = tid[i]
            for j in range(i, n):
                qij = qi * charge[j]
                tj = tid[j]
                aval = a_tab[ti, tj]
                rho = rho_tab[ti, tj]
                c6 = c_tab[ti, tj]
                for ix in range(-nimg, nimg + 1):
                    for iy in range(-nimg, nimg + 1):
                        for iz in range(-nimg, nimg + 1):
                            if i == j and ix == 0 and iy == 0 and iz == 0:
                                continue
                            dx = pos[j, 0] - pos[i, 0] + ix * length
                            dy = pos[j, 1] - pos[i, 1] + iy * length
                            dz = pos[j, 2] - pos[i, 2] + iz * length
                            r2 = dx * dx + dy * dy + dz * dz
                            r = np.sqrt(r2)
                            if r >= rcut or r < 1e-8:
                                continue
                            r_eff = r if r >= R_CORE else R_CORE
                            r2_eff = r_eff * r_eff
                            ar = alpha * r_eff
                            erfc = math.erfc(ar)
                            expa = np.exp(-ar * ar)
                            e_coul = KE * qij * erfc / r_eff
                            d_coul = KE * qij * (
                                -erfc / r2_eff - (2.0 * alpha / np.sqrt(np.pi)) * expa / r_eff
                            )
                            if r < R_CORE:
                                gap = R_CORE - r
                                energy += e_coul + d_coul * (r - R_CORE) + 0.5 * K_WALL * gap * gap
                                d_coul = d_coul - K_WALL * gap
                            else:
                                energy += e_coul
                            d_short = 0.0
                            if aval > 0.0:
                                if r >= R_CORE:
                                    expb = np.exp(-r / rho)
                                    r6 = r2 * r2 * r2
                                    energy += aval * expb - c6 / r6
                                    d_short = -aval / rho * expb + 6.0 * c6 / (r6 * r)
                                else:
                                    rc2 = R_CORE * R_CORE
                                    rc6 = rc2 * rc2 * rc2
                                    expb = np.exp(-R_CORE / rho)
                                    vb = aval * expb - c6 / rc6
                                    db = -aval / rho * expb + 6.0 * c6 / (rc6 * R_CORE)
                                    gap = R_CORE - r
                                    energy += vb + db * (r - R_CORE) + 0.5 * K_WALL * gap * gap
                                    d_short = db - K_WALL * gap
                            if i == j:
                                continue
                            inv = (d_coul + d_short) / r
                            force[i, 0] += inv * dx
                            force[i, 1] += inv * dy
                            force[i, 2] += inv * dz
                            force[j, 0] -= inv * dx
                            force[j, 1] -= inv * dy
                            force[j, 2] -= inv * dz
        energy -= KE * (alpha / np.sqrt(np.pi)) * np.sum(charge * charge)
        pref = KE * 2.0 * np.pi / (length * length * length)
        fpref = KE * 4.0 * np.pi / (length * length * length)
        twopi = 2.0 * np.pi / length
        for kx in range(-kmax, kmax + 1):
            for ky in range(-kmax, kmax + 1):
                for kz in range(-kmax, kmax + 1):
                    if kx == 0 and ky == 0 and kz == 0:
                        continue
                    gk0 = twopi * kx
                    gk1 = twopi * ky
                    gk2 = twopi * kz
                    k2 = gk0 * gk0 + gk1 * gk1 + gk2 * gk2
                    coeff = np.exp(-k2 / (4.0 * alpha * alpha)) / k2
                    sre = 0.0
                    sim = 0.0
                    phase = np.empty(n)
                    for i in range(n):
                        phase[i] = gk0 * pos[i, 0] + gk1 * pos[i, 1] + gk2 * pos[i, 2]
                        sre += charge[i] * np.cos(phase[i])
                        sim += charge[i] * np.sin(phase[i])
                    energy += pref * coeff * (sre * sre + sim * sim)
                    scale = fpref * coeff
                    for i in range(n):
                        cph = np.cos(phase[i])
                        sph = np.sin(phase[i])
                        im = sim * cph - sre * sph
                        bump = -scale * charge[i] * im
                        force[i, 0] += bump * gk0
                        force[i, 1] += bump * gk1
                        force[i, 2] += bump * gk2
        return energy, force

    return energy_forces


ENERGY_FORCES = None


def get_energy():
    global ENERGY_FORCES
    if ENERGY_FORCES is None:
        ENERGY_FORCES = build_energy()
        # Compile on a tiny cell.
        pos = np.zeros((2, 3))
        pos[1, 0] = 2.5
        q = np.array([1.0, -1.0])
        tid = np.array([1, 0], dtype=np.int64)
        ENERGY_FORCES(pos, q, tid, 8.0)
    return ENERGY_FORCES


class PairCalc:
    def __init__(self, charge, tid, length):
        self.charge = np.asarray(charge, dtype=np.float64)
        self.tid = np.asarray(tid, dtype=np.int64)
        self.length = float(length)
        self.results = {}
        self.atoms = None

    def get_potential_energy(self, atoms):
        self._eval(atoms)
        return self.results["energy"]

    def get_forces(self, atoms):
        self._eval(atoms)
        return self.results["forces"]

    def _eval(self, atoms):
        pos = np.ascontiguousarray(atoms.get_positions(), dtype=np.float64)
        # ASE may leave the cell; the calculator assumes a cube of self.length
        # with the origin at 0. Wrap into the box.
        pos = np.mod(pos, self.length)
        energy, forces = get_energy()(pos, self.charge, self.tid, self.length)
        self.results = {"energy": float(energy), "forces": forces}


def arrays_of(symbols, positions):
    symbols = list(symbols)
    charge = np.array([CHARGE[s] for s in symbols], dtype=np.float64)
    tid = np.array([TYPE_ID[s] for s in symbols], dtype=np.int64)
    pos = np.asarray(positions, dtype=np.float64)
    if abs(charge.sum()) > 1e-6:
        raise RuntimeError(f"cell is not neutral: charge {charge.sum()}")
    return symbols, pos, charge, tid


def relax(symbols, positions, length, fmax=0.08, steps=80):
    symbols, pos, charge, tid = arrays_of(symbols, positions)
    atoms = Atoms(symbols=symbols, positions=pos, cell=[length, length, length], pbc=True)
    calc = PairCalc(charge, tid, length)
    # FIRE expects a Calculator. A small adapter:
    from ase.calculators.calculator import Calculator, all_changes

    class _Wrap(Calculator):
        implemented_properties = ["energy", "forces"]

        def __init__(self):
            Calculator.__init__(self)

        def calculate(self, atoms, properties, system_changes):
            Calculator.calculate(self, atoms, properties, system_changes)
            self.results["energy"] = calc.get_potential_energy(atoms)
            self.results["forces"] = calc.get_forces(atoms)

    atoms.calc = _Wrap()
    dyn = FIRE(atoms, logfile=None, maxstep=0.04)
    dyn.run(fmax=fmax, steps=steps)
    energy = float(atoms.get_potential_energy())
    return energy, atoms.get_positions(), atoms.get_chemical_symbols()


def fluorite_sites(n, a_conv):
    """Ideal cation and anion cartesian coordinates of an n x n x n cell."""
    cations = []
    anions = []
    basis_c = ((0.0, 0.0, 0.0), (0.5, 0.5, 0.0), (0.5, 0.0, 0.5), (0.0, 0.5, 0.5))
    basis_a = (
        (0.25, 0.25, 0.25), (0.75, 0.75, 0.25), (0.75, 0.25, 0.75), (0.25, 0.75, 0.75),
        (0.75, 0.75, 0.75), (0.25, 0.25, 0.75), (0.25, 0.75, 0.25), (0.75, 0.25, 0.25),
    )
    for ix in range(n):
        for iy in range(n):
            for iz in range(n):
                origin = np.array([ix, iy, iz], dtype=float)
                for b in basis_c:
                    cations.append((origin + np.array(b)) * a_conv)
                for b in basis_a:
                    anions.append((origin + np.array(b)) * a_conv)
    return np.array(cations), np.array(anions)


def random_cell(n, a_conv, cation_spec, rng, n_vac=None):
    """cation_spec has one symbol per cation site. n_vac anion sites are left empty."""
    cations, anions = fluorite_sites(n, a_conv)
    spec = list(cation_spec)
    rng.shuffle(spec)
    if n_vac is None:
        n_vac = n ** 3
    keep = np.ones(len(anions), dtype=bool)
    if n_vac:
        drop = rng.choice(len(anions), size=int(n_vac), replace=False)
        keep[drop] = False
    symbols = spec + ["O"] * int(keep.sum())
    pos = np.vstack([cations, anions[keep]])
    return symbols, pos, float(n * a_conv)


def composition_ylu(n):
    return ["Y"] * (n ** 3) + ["Lu"] * (n ** 3) + ["Hf"] * (2 * n ** 3)


def per_cation(energy, n):
    return energy / (4 * n ** 3)


def running_mean(values):
    c = np.cumsum(np.asarray(values, dtype=float))
    return c / np.arange(1, len(values) + 1)


def shell_distances(a_conv):
    """First six ideal separations for cation-cation, cation-anion, anion-anion."""
    # One conventional cell plus one image layer is enough to see six shells.
    cations, anions = fluorite_sites(2, a_conv)
    def unique(origin, targets, n_shell):
        d = np.linalg.norm(targets - origin, axis=1)
        d = d[d > 0.2]
        d = np.round(d, 4)
        return np.unique(d)[:n_shell]
    cc = unique(cations[0], cations, 6)
    ca = unique(cations[0], anions, 6)
    aa = unique(anions[0], anions, 6)
    return cc, ca, aa


def pair_counts(symbols, positions, length, shells, tol):
    """Occupation-weighted pair fractions on ideal shells. symbols may include only real atoms;
    vacancies are the missing anion sites and are not in `symbols`. This function is for
    atoms that are present. Correlations that need vacancies use `pair_error`."""
    return None


def mapped_species(ideal_pos, symbols, positions):
    """Put each atom on the nearest ideal site. Returns a species array parallel to ideal_pos.
    Unfilled anion sites stay 'V'."""
    assigned = ["V"] * len(ideal_pos)
    used = np.zeros(len(ideal_pos), dtype=bool)
    # Greedy: closest pairs first.
    dmat = np.linalg.norm(positions[:, None, :] - ideal_pos[None, :, :], axis=2)
    # Minimum image not needed: both sets are inside the same cube, atoms may relax
    # across the boundary. Wrap the difference.
    length = float(np.max(ideal_pos) - np.min(ideal_pos))
    # length is about the cell edge minus a margin. Pass the true edge via positions span.
    return assigned, used, dmat


def assign_to_sites(ideal, symbols, positions, length):
    delta = positions[:, None, :] - ideal[None, :, :]
    delta -= length * np.round(delta / length)
    dist = np.linalg.norm(delta, axis=2)
    order = np.argsort(dist, axis=None)
    taken_atom = np.zeros(len(symbols), dtype=bool)
    taken_site = np.zeros(len(ideal), dtype=bool)
    species = np.array(["V"] * len(ideal), dtype=object)
    for flat in order:
        atom, site = np.unravel_index(flat, dist.shape)
        if taken_atom[atom] or taken_site[site]:
            continue
        if dist[atom, site] > 2.0:
            continue
        taken_atom[atom] = True
        taken_site[site] = True
        species[site] = symbols[atom]
        if taken_atom.all():
            break
    return species


def shell_error(species_a, species_b, pos_a, pos_b, length, shells, same):
    """Mean absolute deviation of pair fractions from the random product, one value per shell."""
    errors = []
    if same:
        kinds = sorted(set(species_a))
        conc = {k: np.mean(species_a == k) for k in kinds}
        n = len(species_a)
        for shell in shells:
            counts = {(i, j): 0 for i in kinds for j in kinds}
            total = 0
            for i in range(n):
                d = pos_a - pos_a[i]
                d -= length * np.round(d / length)
                dist = np.linalg.norm(d, axis=1)
                hit = np.where(np.abs(dist - shell) < 0.12)[0]
                for j in hit:
                    if j == i:
                        continue
                    counts[(species_a[i], species_a[j])] += 1
                    total += 1
            if total == 0:
                errors.append(np.nan)
                continue
            dev = 0.0
            for i in kinds:
                for j in kinds:
                    dev += abs(counts[(i, j)] / total - conc[i] * conc[j])
            errors.append(dev / (len(kinds) ** 2))
    else:
        kinds_a = sorted(set(species_a))
        kinds_b = sorted(set(species_b))
        ca = {k: np.mean(species_a == k) for k in kinds_a}
        cb = {k: np.mean(species_b == k) for k in kinds_b}
        for shell in shells:
            counts = {(i, j): 0 for i in kinds_a for j in kinds_b}
            total = 0
            for i in range(len(pos_a)):
                d = pos_b - pos_a[i]
                d -= length * np.round(d / length)
                dist = np.linalg.norm(d, axis=1)
                hit = np.where(np.abs(dist - shell) < 0.12)[0]
                for j in hit:
                    counts[(species_a[i], species_b[j])] += 1
                    total += 1
            if total == 0:
                errors.append(np.nan)
                continue
            dev = 0.0
            for i in kinds_a:
                for j in kinds_b:
                    dev += abs(counts[(i, j)] / total - ca[i] * cb[j])
            errors.append(dev / (len(kinds_a) * len(kinds_b)))
    return np.array(errors)


def rdf_hist(pos_a, pos_b, length, rmax, dr, same):
    edges = np.arange(0.5, rmax, dr)
    counts = np.zeros(len(edges) - 1)
    for i in range(len(pos_a)):
        d = pos_b - pos_a[i]
        d -= length * np.round(d / length)
        dist = np.linalg.norm(d, axis=1)
        if same:
            dist = dist[dist > 1e-6]
        hist, _ = np.histogram(dist, bins=edges)
        counts += hist
    r = 0.5 * (edges[:-1] + edges[1:])
    na = len(pos_a)
    nb = len(pos_b) - (1 if same else 0)
    shell = 4.0 * np.pi * r * r * dr
    volume = length ** 3
    # counts is the sum over origins of the number of neighbors, so it is
    # the ordered-pair count. For a==b each unordered pair was counted twice
    # because every atom is an origin. The paper's n_ab is that neighbor count.
    g = counts * volume / (shell * na * max(nb, 1))
    return r, gaussian_filter1d(g, 1.0)


def ideal_lines(pos_a, pos_b, length, same):
    d = pos_b - pos_a[0]
    d -= length * np.round(d / length)
    dist = np.linalg.norm(d, axis=1)
    dist = dist[dist > 0.3]
    return np.unique(np.round(dist, 3))[:8]


def make_sqs_96(a_conv):
    import sqsgenerator as sqs
    from pymatgen.core import Structure

    n = 2
    host_symbols, host_pos, length = random_cell(n, a_conv, composition_ylu(n), np.random.default_rng(0))
    # Rebuild a fully occupied host: cations plus every anion site as O, then let SQS place vacancies.
    cations, anions = fluorite_sites(n, a_conv)
    spec = composition_ylu(n)
    # Host must be one species per sublattice for sqsgenerator split mode.
    cat_sym = ["Hf"] * len(cations)
    an_sym = ["O"] * len(anions)
    frac_c = cations / length
    frac_a = anions / length
    structure = Structure(
        [[length, 0, 0], [0, length, 0], [0, 0, length]],
        cat_sym + an_sym,
        np.vstack([frac_c, frac_a]),
    )
    n_cat = len(cations)
    n_each = n ** 3
    n_vac = n ** 3
    n_o = len(anions) - n_vac
    cfg = {
        "iterations": 100000,
        "sublattice_mode": "split",
        "structure": {
            "lattice": structure.lattice.matrix.tolist(),
            "coords": structure.frac_coords.tolist(),
            "species": [site.specie.symbol for site in structure],
        },
        "composition": [
            {"sites": "Hf", "Y": n_each, "Lu": n_each, "Hf": 2 * n_each},
            {"sites": "O", "O": n_o, "0": n_vac},
        ],
        "shell_weights": {1: 1.0, 2: 0.5, 3: 0.25},
        "max_results_per_objective": 1,
        "seed": [1, 2],
        "thread_config": [1],
    }
    parsed = sqs.parse_config(cfg)
    if type(parsed).__name__ == "ParseError":
        raise RuntimeError(f"sqs {parsed.key}: {parsed.msg}")
    best = sqs.optimize(parsed).best()
    bare = best.structure().without_vacancies()
    out = sqs.to_pymatgen(bare)
    symbols = [site.specie.symbol for site in out]
    pos = np.array(out.cart_coords)
    return symbols, pos, float(out.lattice.a), float(best.objective)


def load_sqs_324():
    from pymatgen.core import Structure

    structure = Structure.from_file(SQS_324)
    symbols = [site.specie.symbol for site in structure]
    return symbols, np.array(structure.cart_coords), float(structure.lattice.a)


def collect():
    rng = np.random.default_rng(7)
    energies = {n: [] for n in N_RANDOM}
    relaxed_324 = []
    print("compiling pair potential", flush=True)
    get_energy()
    for n, n_sample in N_RANDOM.items():
        for i in range(n_sample):
            symbols, pos, length = random_cell(n, A_CONV, composition_ylu(n), rng)
            energy, new_pos, new_sym = relax(symbols, pos, length)
            energies[n].append(per_cation(energy, n))
            if n == 3:
                relaxed_324.append((new_sym, new_pos, length))
            print(f"random N={n} {i + 1}/{n_sample}  {energies[n][-1]:.4f} eV/cation", flush=True)
    print("96-site SQS", flush=True)
    s96, p96, l96, obj96 = make_sqs_96(A_CONV)
    e96, p96r, s96r = relax(s96, p96, l96, steps=120)
    print("324-site SQS", flush=True)
    s324, p324, l324 = load_sqs_324()
    e324, p324r, s324r = relax(s324, p324, l324, steps=120)
    print("end members", flush=True)
    end = {}
    for name, spec_fn, vac_fn in (
        ("HfO2", lambda n: ["Hf"] * (4 * n ** 3), lambda n: 0),
        ("YO1.5", lambda n: ["Y"] * (4 * n ** 3), lambda n: 2 * n ** 3),
        ("LuO1.5", lambda n: ["Lu"] * (4 * n ** 3), lambda n: 2 * n ** 3),
    ):
        vals = []
        n = 2
        n_sample = 1 if name == "HfO2" else N_ENDMEMBER
        for i in range(n_sample):
            symbols, pos, length = random_cell(
                n, A_CONV, spec_fn(n), rng, n_vac=vac_fn(n)
            )
            energy, _, _ = relax(symbols, pos, length, steps=60)
            vals.append(per_cation(energy, n))
            print(f"{name} {i + 1} {vals[-1]:.4f}", flush=True)
        end[name] = float(np.mean(vals))
    payload = {
        "energies": {str(k): v for k, v in energies.items()},
        "e96": per_cation(e96, 2),
        "e324": per_cation(e324, 3),
        "obj96": obj96,
        "end": end,
        "a_conv": A_CONV,
    }
    # Positions are large; store only what the later figures need.
    np.savez_compressed(
        OUT_DIR / "relaxed_cache.npz",
        e_n2=np.array(energies[2]),
        e_n3=np.array(energies[3]),
        e_n4=np.array(energies[4]),
        e_n5=np.array(energies[5]),
        s96=np.array(s96r),
        p96=p96r,
        s324=np.array(s324r),
        p324=p324r,
        p324_0=p324,
        s324_0=np.array(s324),
        **{f"rsym{i}": np.array(sym) for i, (sym, _, _) in enumerate(relaxed_324)},
        **{f"rpos{i}": pos for i, (_, pos, _) in enumerate(relaxed_324)},
    )
    (OUT_DIR / "summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload, relaxed_324, (s96r, p96r, l96), (s324, p324, s324r, p324r, l324)


def mixing(e_per_cation, end):
    # (Y0.25 Lu0.25 Hf0.5)O1.75
    return e_per_cation - 0.25 * end["YO1.5"] - 0.25 * end["LuO1.5"] - 0.5 * end["HfO2"]


def plot_all(payload, relaxed_324, sqs96, sqs324):
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    end = payload["end"]
    series = {int(k): np.array(v) for k, v in payload["energies"].items()}
    ref = float(np.mean(series[5]))
    # Figure 2
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    colors = {2: "#B279A2", 3: "#F58518", 4: "#4C78A8", 5: "#54A24B"}
    labels = {2: "2x2x2  96 sites", 3: "3x3x3  324 sites", 4: "4x4x4  768 sites", 5: "5x5x5  1500 sites"}
    for n, values in series.items():
        delta = (running_mean(values) - ref) * EV_TO_KJ
        ax.plot(np.arange(1, len(delta) + 1), delta, color=colors[n], lw=1.6, label=labels[n])
    ax.axhline(0.0, color="#444444", lw=0.8)
    ax.set_xlabel("number of random samples")
    ax.set_ylabel("mean energy - 5x5x5 mean (kJ/mol per cation)")
    ax.set_title("(YLu)$_2$Hf$_2$O$_7$ random fluorite (Fig. 2)")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig2_convergence.png", dpi=150)
    plt.close(fig)

    # Figure 3
    h = mixing(series[3], end) * EV_TO_KJ
    m96 = mixing(payload["e96"], end) * EV_TO_KJ
    m324 = mixing(payload["e324"], end) * EV_TO_KJ
    mean = float(np.mean(h))
    sem = float(np.std(h, ddof=1) / np.sqrt(len(h)))
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ax.hist(h, bins=12, color="#4C78A8", alpha=0.85, edgecolor="white")
    ax.axvline(mean, color="#333333", lw=1.2, label=f"random mean  {mean:.1f}")
    ax.axvspan(mean - 2 * sem, mean + 2 * sem, color="#333333", alpha=0.12, label="+/- 2 SEM")
    ax.axvline(m96, color="#E45756", lw=1.6, label=f"96-site SQS  {m96:.1f}")
    ax.axvline(m324, color="#F58518", lw=1.6, label=f"324-site SQS  {m324:.1f}")
    ax.set_xlabel("mixing enthalpy (kJ/mol per cation)")
    ax.set_ylabel("number of 3x3x3 random samples")
    ax.set_title("(YLu)$_2$Hf$_2$O$_7$ (Fig. 3)")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_histogram.png", dpi=150)
    plt.close(fig)

    # Figure 4
    err96 = abs(m96 - mean)
    err324 = abs(m324 - mean)
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.bar([0, 1], [err96, err324], color=["#E45756", "#F58518"], width=0.62)
    ax.set_xticks([0, 1], ["96-site SQS", "324-site SQS"])
    ax.set_ylabel("|dH_SQS - dH_random| (kJ/mol per cation)")
    ax.set_title("(YLu)$_2$Hf$_2$O$_7$ (Fig. 4)")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig4_sqs_error.png", dpi=150)
    plt.close(fig)

    # Figure 6, correlations after mapping relaxed atoms back onto ideal sites.
    s96, p96, l96 = sqs96
    s324_0, p324_0, s324, p324, l324 = sqs324
    cc, ca, aa = shell_distances(A_CONV)

    def errors_of(symbols, positions, length, n):
        cations, anions = fluorite_sites(n, A_CONV)
        spec_c = assign_to_sites(cations, 
            [s for s in symbols if s != "O"],
            positions[np.array([s != "O" for s in symbols])],
            length)
        # Anion sites: O or V. Pass oxygens only; unfilled sites remain V.
        oxy_pos = positions[np.array([s == "O" for s in symbols])]
        spec_a = assign_to_sites(anions, ["O"] * len(oxy_pos), oxy_pos, length)
        e_cc = shell_error(spec_c, spec_c, cations, cations, length, cc, True)
        e_ca = shell_error(spec_c, spec_a, cations, anions, length, ca, False)
        e_aa = shell_error(spec_a, spec_a, anions, anions, length, aa, True)
        return e_cc, e_ca, e_aa

    e96_cc, e96_ca, e96_aa = errors_of(s96, p96, l96, 2)
    e324_cc, e324_ca, e324_aa = errors_of(s324, p324, l324, 3)
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.8), sharey=True)
    groups = (
        (e96_cc, e324_cc, "cation-cation"),
        (e96_ca, e324_ca, "cation-anion"),
        (e96_aa, e324_aa, "anion-anion"),
    )
    for ax, (a, b, title) in zip(axes, groups):
        diff = b - a  # positive when the 96-site error is smaller
        colors = ["#E45756" if v > 0 else "#4C78A8" for v in diff]
        ax.bar(np.arange(1, len(diff) + 1), diff, color=colors)
        ax.axhline(0.0, color="#333333", lw=0.8)
        ax.set_xlabel("neighbor shell")
        ax.set_title(title)
    axes[0].set_ylabel("error(324) - error(96)")
    fig.suptitle("Pair-correlation error after relaxation (Fig. 6)   red: 96 closer    blue: 324 closer", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig6_correlation.png", dpi=150)
    plt.close(fig)

    # Figure 7. A few pair types, SQS versus the mean of the relaxed random 3x3x3 cells.
    def select(symbols, positions, kinds):
        mask = np.array([s in kinds for s in symbols])
        return positions[mask]

    fig, axes = plt.subplots(2, 3, figsize=(10.4, 6.2))
    panels = (
        ({"Hf"}, {"Hf"}, "Hf\u2013Hf", True),
        ({"Y", "Lu"}, {"Y", "Lu"}, "RE\u2013RE", True),
        ({"Hf"}, {"Y", "Lu"}, "Hf\u2013RE", False),
        ({"Hf"}, {"O"}, "Hf\u2013O", False),
        ({"Y", "Lu"}, {"O"}, "RE\u2013O", False),
        ({"O"}, {"O"}, "O\u2013O", True),
    )
    rmax, dr = 8.0, 0.02
    length = 3 * A_CONV
    for ax, (ka, kb, title, same) in zip(axes.ravel(), panels):
        curves = []
        for sym, pos, _L in relaxed_324:
            r, g = rdf_hist(select(sym, pos, ka), select(sym, pos, kb), length, rmax, dr, same)
            curves.append(g)
        mean = np.mean(curves, axis=0)
        _, g96 = rdf_hist(select(s96, p96, ka), select(s96, p96, kb), l96, rmax, dr, same)
        _, g324 = rdf_hist(select(s324, p324, ka), select(s324, p324, kb), l324, rmax, dr, same)
        # 96-site cell is smaller, so its r grid matches only while r < L/2.
        ax.plot(r, mean, color="#333333", lw=1.3, label="3x3x3 random mean")
        ax.plot(r, g324, color="#F58518", lw=1.2, label="324 SQS")
        n96 = min(len(r), len(g96))
        ax.plot(r[:n96], g96[:n96], color="#E45756", lw=1.0, label="96 SQS")
        ideal = ideal_lines(
            select(s324_0, p324_0, ka), select(s324_0, p324_0, kb), l324, same
        )
        for x in ideal:
            if x < rmax:
                ax.axvline(x, color="#888888", lw=0.5)
        ax.set_xlim(0.5, rmax)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("r (\u00c5)")
    axes[0, 0].legend(frameon=False, fontsize=7)
    axes[0, 0].set_ylabel("g(r)")
    axes[1, 0].set_ylabel("g(r)")
    fig.suptitle("(YLu)$_2$Hf$_2$O$_7$ radial distribution after relaxation (Fig. 7)", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig7_rdf.png", dpi=150)
    plt.close(fig)
    print("figures written", OUT_DIR, flush=True)
    return {"mean": mean, "sem": sem, "m96": m96, "m324": m324, "err96": err96, "err324": err324}


def plot_fig5(s324_0, p324_0, s324, p324, length):
    """Dark = unrelaxed, pale = relaxed. Same coloring as the paper's Figure 5."""
    from matplotlib.lines import Line2D

    def project(pts):
        ay, ax = np.radians(20.0), np.radians(-12.0)
        cy, sy = np.cos(ay), np.sin(ay)
        cx, sx = np.cos(ax), np.sin(ax)
        x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
        x1 = cy * x + sy * z
        z1 = -sy * x + cy * z
        y2 = cx * y - sx * z1
        z2 = sx * y + cx * z1
        return np.column_stack([x1, y2, z2]), z2

    color = {"Hf": "#2E4C9A", "Y": "#E2B423", "Lu": "#E2B423", "O": "#D62828"}
    pale = {"Hf": "#A9C4F5", "Y": "#F8E7A0", "Lu": "#F8E7A0", "O": "#F4A3A0"}
    radius = {"Hf": 0.42, "Y": 0.42, "Lu": 0.42, "O": 0.26}
    fig, ax = plt.subplots(figsize=(6.6, 6.4))
    fig.patch.set_facecolor("white")
    # Bonds of the unrelaxed cation-oxygen net, clipped to the cube.
    p0 = np.asarray(p324_0)
    s0 = list(s324_0)
    oxy = np.array([s == "O" for s in s0])
    cat = ~oxy
    cutoff = 1.15 * A_CONV * np.sqrt(3.0) / 4.0
    for origin, dest_block in ((p0[oxy], p0[cat]),):
        for i, start in enumerate(origin):
            d = dest_block - start
            d -= length * np.round(d / length)
            dist = np.linalg.norm(d, axis=1)
            for end in start + d[dist < cutoff]:
                if np.any(end < -0.2) or np.any(end > length + 0.2):
                    continue
                seg, _ = project(np.vstack([start, end]))
                ax.plot(seg[:, 0], seg[:, 1], color="#C5C5C5", lw=0.4, zorder=1)
    pts = np.vstack([p324_0, p324])
    cols = [color[s] for s in s324_0] + [pale[s] for s in s324]
    rads = [radius[s] for s in s324_0] + [radius[s] for s in s324]
    xy, depth = project(pts)
    for index in np.argsort(depth):
        ax.scatter(
            [xy[index, 0]], [xy[index, 1]],
            s=(rads[index] * 28) ** 2, c=cols[index],
            linewidths=0, zorder=10 + depth[index],
        )
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Dark: unrelaxed    pale: relaxed\n(YLu)$_2$Hf$_2$O$_7$  3x3x3 (Fig. 5)")
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#2E4C9A", markersize=8, label="Hf"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#E2B423", markersize=8, label="RE"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#D62828", markersize=6, label="O"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#A9C4F5", markersize=8, label="relaxed"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT_DIR / "fig5_relaxation.png", dpi=140)
    plt.close(fig)


def replot():
    """Redraw figures 2-7 from the saved cache. Does not relax again."""
    payload = json.loads((OUT_DIR / "summary.json").read_text(encoding="utf-8"))
    cache = np.load(OUT_DIR / "relaxed_cache.npz", allow_pickle=True)
    ids = sorted(int(k.replace("rsym", "")) for k in cache.files if k.startswith("rsym"))
    relaxed_324 = [
        (list(cache[f"rsym{i}"]), cache[f"rpos{i}"], 3 * A_CONV) for i in ids
    ]
    sqs96 = (list(cache["s96"]), cache["p96"], 2 * A_CONV)
    sqs324 = (
        list(cache["s324_0"]), cache["p324_0"],
        list(cache["s324"]), cache["p324"], 3 * A_CONV,
    )
    plot_all(payload, relaxed_324, sqs96, sqs324)
    s0, p0, sR, pR, length = sqs324
    plot_fig5(s0, p0, sR, pR, length)
    print("rewrote figures from cache", OUT_DIR, flush=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload, relaxed_324, sqs96, sqs324 = collect()
    stats = plot_all(payload, relaxed_324, sqs96, sqs324)
    s0, p0, sR, pR, length = sqs324
    plot_fig5(s0, p0, sR, pR, length)
    print(json.dumps({k: round(float(v), 3) for k, v in stats.items()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--replot":
        replot()
    else:
        main()
