"""Interactive STEP/IGES meshing with Gmsh.

Choose a CAD file, mesh dimensionality, element type, and output path.
"""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import gmsh


def choose_inputs():
    root = tk.Tk()
    root.withdraw()
    root.update()

    cad_file = filedialog.askopenfilename(
        title="Choose a CAD model",
        filetypes=[
            ("CAD files", "*.step *.stp *.iges *.igs *.brep *.x_t *.x_b"),
            ("All files", "*.*"),
        ],
    )
    if not cad_file:
        root.destroy()
        return None

    dimension = simpledialog.askstring(
        "Mesh dimension", "Choose mesh dimension: enter 2 for 2D or 3 for 3D", initialvalue="3", parent=root
    )
    if dimension is None:
        root.destroy()
        return None
    dimension = dimension.strip()
    if dimension not in {"2", "3"}:
        messagebox.showerror("Invalid choice", "Enter 2 for 2D or 3 for 3D.", parent=root)
        root.destroy()
        return None

    if dimension == "2":
        elements = {"1": "TRI3", "2": "Quad4", "3": "Tri3+Quad4"}
        prompt = (
            "Choose 2D elements:\n"
            "1 = TRI3 (triangles)\n"
            "2 = Quad4 (quadrilaterals)\n"
            "3 = Mixed TRI3 + Quad4"
        )
        default = "1"
    else:
        elements = {"1": "Tetra4", "2": "Tetra10"}
        prompt = "Choose 3D elements:\n1 = Tetra4 (linear tetrahedra)\n2 = Tetra10 (quadratic tetrahedra)"
        default = "1"

    choice = simpledialog.askstring("Element type", prompt, initialvalue=default, parent=root)
    if choice is None:
        root.destroy()
        return None
    choice = choice.strip()
    if choice not in elements:
        messagebox.showerror("Invalid choice", "Choose 1 or 2.", parent=root)
        root.destroy()
        return None

    cad_path = Path(cad_file)
    default_output = cad_path.with_name(f"{cad_path.stem}_{dimension}D_{elements[choice]}.msh")
    output_file = filedialog.asksaveasfilename(
        title="Save mesh as",
        initialdir=str(default_output.parent),
        initialfile=default_output.name,
        defaultextension=".msh",
        filetypes=[("Gmsh mesh", "*.msh"), ("All files", "*.*")],
    )
    root.destroy()
    if not output_file:
        return None
    return cad_path, int(dimension), elements[choice], Path(output_file)


def main():
    selected = choose_inputs()
    if selected is None:
        print("Cancelled.")
        return
    cad_file, dimension, element_type, output_file = selected

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 1)
        gmsh.model.add(cad_file.stem)
        gmsh.model.occ.importShapes(str(cad_file))
        gmsh.model.occ.synchronize()

        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.3)
        gmsh.option.setNumber("Mesh.MeshSizeMax", 2.0)
        gmsh.option.setNumber("Mesh.ElementOrder", 2 if element_type == "Tetra10" else 1)

        if dimension == 2:
            if element_type in {"Quad4", "Tri3+Quad4"}:
                # Recombine where possible. Mixed mode retains triangles where
                # quadrilateral recombination is not possible.
                gmsh.option.setNumber("Mesh.RecombineAll", 1)
                gmsh.option.setNumber("Mesh.RecombinationAlgorithm", 1)
            gmsh.model.mesh.generate(2)
        else:
            gmsh.model.mesh.generate(3)

        gmsh.write(str(output_file))
        print(f"{element_type} {dimension}D mesh saved to: {output_file.resolve()}")
        gmsh.fltk.run()
    finally:
        gmsh.finalize()


if __name__ == "__main__":
    main()
