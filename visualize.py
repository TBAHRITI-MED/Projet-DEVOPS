"""
=============================================================================
  VISUALISATION DES RÉSULTATS
=============================================================================
  Génère les graphiques pour le rapport et la présentation.
  
  Usage :
    python visualize.py results/results_XXXXXXXX_XXXXXX.csv
=============================================================================
"""

import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import numpy as np

matplotlib.use("Agg")  # Backend sans GUI

# Style moderne
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.family": "sans-serif",
    "font.size": 12,
})

# Palette cohérente avec les slides
COLORS = {
    "zero_shot": "#00B4D8",
    "few_shot": "#0D9488",
    "chain_of_thought": "#10B981",
    "gpt-4o-mini": "#00B4D8",
    "mistral-small": "#F59E0B",
}


def load_results(csv_path: str) -> pd.DataFrame:
    """Charge les résultats depuis le CSV."""
    df = pd.read_csv(csv_path)
    print(f"📊 {len(df)} résultats chargés depuis {csv_path}")
    return df


def plot_diagnostic_scores(df: pd.DataFrame, output_dir: str):
    """Graphique : Score diagnostic par modèle × stratégie."""
    fig, ax = plt.subplots(figsize=(10, 6))

    pivot = df.pivot_table(
        values="diagnostic_score",
        index="model",
        columns="strategy",
        aggfunc="mean"
    )

    x = np.arange(len(pivot.index))
    width = 0.25
    strategies = pivot.columns.tolist()

    for i, strategy in enumerate(strategies):
        bars = ax.bar(
            x + i * width,
            pivot[strategy],
            width,
            label=strategy.replace("_", " ").title(),
            color=COLORS.get(strategy, "#999999"),
            edgecolor="white",
            linewidth=0.5,
        )
        # Annotations
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 4), textcoords="offset points",
                ha="center", va="bottom", fontsize=11, fontweight="bold"
            )

    ax.set_xlabel("Modèle", fontsize=13)
    ax.set_ylabel("Score Diagnostic (/3)", fontsize=13)
    ax.set_title("Score Diagnostic Moyen par Modèle et Stratégie", fontsize=15, fontweight="bold")
    ax.set_xticks(x + width)
    ax.set_xticklabels(pivot.index, fontsize=12)
    ax.set_ylim(0, 3.5)
    ax.legend(fontsize=11, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    path = os.path.join(output_dir, "diagnostic_scores.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅ {path}")


def plot_remediation_scores(df: pd.DataFrame, output_dir: str):
    """Graphique : Score remédiation par modèle × stratégie."""
    fig, ax = plt.subplots(figsize=(10, 6))

    pivot = df.pivot_table(
        values="remediation_score",
        index="model",
        columns="strategy",
        aggfunc="mean"
    )

    x = np.arange(len(pivot.index))
    width = 0.25
    strategies = pivot.columns.tolist()

    for i, strategy in enumerate(strategies):
        bars = ax.bar(
            x + i * width,
            pivot[strategy],
            width,
            label=strategy.replace("_", " ").title(),
            color=COLORS.get(strategy, "#999999"),
            edgecolor="white",
            linewidth=0.5,
        )
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 4), textcoords="offset points",
                ha="center", va="bottom", fontsize=11, fontweight="bold"
            )

    ax.set_xlabel("Modèle", fontsize=13)
    ax.set_ylabel("Score Remédiation (/3)", fontsize=13)
    ax.set_title("Score Remédiation Moyen par Modèle et Stratégie", fontsize=15, fontweight="bold")
    ax.set_xticks(x + width)
    ax.set_xticklabels(pivot.index, fontsize=12)
    ax.set_ylim(0, 3.5)
    ax.legend(fontsize=11, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    path = os.path.join(output_dir, "remediation_scores.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅ {path}")


def plot_response_times(df: pd.DataFrame, output_dir: str):
    """Graphique : Temps de réponse par modèle × stratégie."""
    fig, ax = plt.subplots(figsize=(10, 6))

    pivot = df.pivot_table(
        values="time_seconds",
        index="model",
        columns="strategy",
        aggfunc="mean"
    )

    x = np.arange(len(pivot.index))
    width = 0.25
    strategies = pivot.columns.tolist()

    for i, strategy in enumerate(strategies):
        bars = ax.bar(
            x + i * width,
            pivot[strategy],
            width,
            label=strategy.replace("_", " ").title(),
            color=COLORS.get(strategy, "#999999"),
            edgecolor="white",
            linewidth=0.5,
        )
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}s",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 4), textcoords="offset points",
                ha="center", va="bottom", fontsize=11, fontweight="bold"
            )

    ax.set_xlabel("Modèle", fontsize=13)
    ax.set_ylabel("Temps de réponse (secondes)", fontsize=13)
    ax.set_title("Temps de Réponse Moyen par Modèle et Stratégie", fontsize=15, fontweight="bold")
    ax.set_xticks(x + width)
    ax.set_xticklabels(pivot.index, fontsize=12)
    ax.legend(fontsize=11, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    path = os.path.join(output_dir, "response_times.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅ {path}")


def plot_command_accuracy(df: pd.DataFrame, output_dir: str):
    """Graphique : Taux de commande correcte par modèle × stratégie."""
    fig, ax = plt.subplots(figsize=(10, 6))

    pivot = df.pivot_table(
        values="command_correct",
        index="model",
        columns="strategy",
        aggfunc="mean"
    ) * 100

    x = np.arange(len(pivot.index))
    width = 0.25
    strategies = pivot.columns.tolist()

    for i, strategy in enumerate(strategies):
        bars = ax.bar(
            x + i * width,
            pivot[strategy],
            width,
            label=strategy.replace("_", " ").title(),
            color=COLORS.get(strategy, "#999999"),
            edgecolor="white",
            linewidth=0.5,
        )
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.0f}%",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 4), textcoords="offset points",
                ha="center", va="bottom", fontsize=11, fontweight="bold"
            )

    ax.set_xlabel("Modèle", fontsize=13)
    ax.set_ylabel("Commande kubectl correcte (%)", fontsize=13)
    ax.set_title("Taux de Commandes kubectl Correctes", fontsize=15, fontweight="bold")
    ax.set_xticks(x + width)
    ax.set_xticklabels(pivot.index, fontsize=12)
    ax.set_ylim(0, 110)
    ax.legend(fontsize=11, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    path = os.path.join(output_dir, "command_accuracy.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅ {path}")


def plot_heatmap(df: pd.DataFrame, output_dir: str):
    """Heatmap : Score diagnostic par scénario × (modèle + stratégie)."""
    fig, ax = plt.subplots(figsize=(12, 6))

    df["config"] = df["model"] + "\n" + df["strategy"].str.replace("_", " ")
    pivot = df.pivot_table(
        values="diagnostic_score",
        index="scenario",
        columns="config",
        aggfunc="mean"
    )

    cmap = plt.cm.RdYlGn
    im = ax.imshow(pivot.values, cmap=cmap, aspect="auto", vmin=0, vmax=3)

    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, fontsize=9, rotation=45, ha="right")
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=11)

    # Annotations dans les cellules
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            val = pivot.values[i, j]
            color = "white" if val < 1.5 else "black"
            ax.text(j, i, f"{val:.1f}", ha="center", va="center",
                    fontsize=12, fontweight="bold", color=color)

    plt.colorbar(im, ax=ax, label="Score (/3)")
    ax.set_title("Heatmap : Score Diagnostic par Scénario et Configuration",
                 fontsize=14, fontweight="bold")

    plt.tight_layout()
    path = os.path.join(output_dir, "heatmap_diagnostic.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅ {path}")


def generate_all_charts(csv_path: str):
    """Génère tous les graphiques."""
    output_dir = os.path.dirname(csv_path) or "results"
    os.makedirs(output_dir, exist_ok=True)

    df = load_results(csv_path)

    print("\n📈 Génération des graphiques...")
    plot_diagnostic_scores(df, output_dir)
    plot_remediation_scores(df, output_dir)
    plot_response_times(df, output_dir)
    plot_command_accuracy(df, output_dir)
    plot_heatmap(df, output_dir)
    print(f"\n✅ Tous les graphiques générés dans {output_dir}/")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python visualize.py results/results_XXXXXXXX.csv")
        print("\nCherche le dernier fichier CSV dans results/...")

        # Trouver le dernier CSV
        results_dir = "results"
        if os.path.isdir(results_dir):
            csvs = sorted([f for f in os.listdir(results_dir) if f.endswith(".csv")])
            if csvs:
                csv_path = os.path.join(results_dir, csvs[-1])
                print(f"  Trouvé : {csv_path}")
                generate_all_charts(csv_path)
            else:
                print("  ❌ Aucun CSV trouvé. Lancez d'abord main.py.")
        else:
            print("  ❌ Dossier results/ introuvable. Lancez d'abord main.py.")
    else:
        generate_all_charts(sys.argv[1])
