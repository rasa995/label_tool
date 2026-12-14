# Label Description Tool (QGIS)

A QGIS Processing script that sets the **legend labels** of a layer with
categorized symbology from an attribute field, and can optionally **sort the
categories** by another field.

## What it does

For every category of a layer with **categorized** symbology (*Kategorisiert*):

1. **Label**: sets the category label to the value of a chosen label field.
   Features are matched to categories through the symbol field.
2. **Sorting** (optional): orders the categories by a sort field, ascending or
   descending. NULL values and the "all other values" category stay at the bottom.

The symbology is changed on the layer itself, and the map is redrawn.

## Requirements

- QGIS 3.x & QGIS 4.x
- A vector layer with **categorized** symbology based on a **field**, not an
  expression.
- Only text, integer and decimal fields can be used.

## Installation

1. Download `label_description_tool.py`.
2. In QGIS, open the **Processing Toolbox** (`Ctrl+Alt+T`).
3. Click the Python icon at the top of the toolbox and choose
   **Add Script to Toolbox…**, then select the file.
4. The tool appears under **Scripts** as **Label Description Tool**.

## Parameters

The parameter names in QGIS are in German.

| Parameter (name in QGIS) | Required | Description |
|---|---|---|
| Feature-Layer | yes | The layer whose categorized symbology is updated. |
| Symbol-Feld | no | Field used to match features to categories. If empty, the field of the symbology is used. |
| Label-Text | yes | Field whose value becomes the category label. |
| Sortierfeld | no | Field used to sort the categories. If empty, the order is not changed. |
| Sortierreihenfolge | no | `aufsteigend` (ascending, default) or `absteigend` (descending). |

**Example**

A layer is categorized by the field `CODE` with the values `1`, `2` and `3`.
Running the tool with **Label-Text** = `NAME` and **Sortierfeld** = `NAME`
replaces the legend labels `1`, `2`, `3` with the matching names, for example
`Forest`, `Grassland`, `Water`, in alphabetical order.

## Errors and warnings

The tool stops with an error if:

- the layer's symbology is not categorized,
- the categorization uses an expression and not a field,
- a selected field has an unsupported type.

It shows a warning if some symbology values have no matching feature (those
categories keep their label), or if the categories cannot be sorted.

## License

This project is released under the [MIT License](LICENSE).
