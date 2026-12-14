# Label Description Tool (QGIS)

A QGIS Processing script that writes **labels and descriptions into the legend
categories** of a layer with categorized symbology, and can optionally **sort
those categories** by a field.

It is a QGIS port of an ArcGIS Pro tool (LfU). The parameter names and messages
in the tool are in German.

## What it does

For every category of a layer with **categorized** symbology (*Kategorisiert*):

1. **Label**: sets the category label to the value of a chosen label field.
   Features are matched to categories through the symbol field.
2. **Description**: appends a description text below the label as a new line.
   The text can contain `[FieldName]` placeholders, which are replaced with the
   feature's attribute values. QGIS categories have no separate description
   attribute like ArcGIS does, so the description becomes part of the label.
3. **Sorting** (optional): orders the categories by a sort field, ascending or
   descending. NULL values and the "all other values" category stay at the bottom.

The symbology is changed on the layer itself, and the map is redrawn.

## Requirements

- QGIS 3.x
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

| Parameter (German name in QGIS) | Required | Description |
|---|---|---|
| Feature-Layer | yes | The layer whose categorized symbology is updated. |
| Symbol-Feld | no | Field used to match features to categories. If empty, the field of the symbology is used. |
| Label-Text | yes | Field whose value becomes the category label. |
| Beschreibungs Feld | no | Field that replaces the empty placeholder `[]` in the description text. |
| Beschreibungs-Text | no | Description template, see below. |
| Excel Zeilenumbruch | no | Removes all line breaks from the description (replaces them with spaces). |
| Individueller Zeilenumbruch nach Zeichenkette | no | Inserts a line break after each occurrence of this text. |
| Sortierfeld | no | Field used to sort the categories. If empty, the order is not changed. |
| Sortierreihenfolge | no | `aufsteigend` (ascending, default) or `absteigend` (descending). |

### Description text syntax

- `[FieldName]` is replaced with the value of that field.
- `[]` is replaced with the field chosen in **Beschreibungs Feld**.
- `;` and each new line in the text box become a line break in the legend.
- A fixed text without placeholders is appended to **every** category. Running
  the tool again does not append it twice.

**Example**

With the description text

```
Area: [AREA_HA] ha;Status: [STATUS]
```

a category labelled from the field `NAME` looks like this in the legend:

```
Forest North
Area: 12.5 ha
Status: protected
```

## Errors and warnings

The tool stops with an error if:

- the layer's symbology is not categorized,
- the categorization uses an expression and not a field,
- a selected field has an unsupported type,
- a `[FieldName]` placeholder refers to a field that does not exist.

It shows a warning if the number of `[` and `]` does not match, if some symbology
values have no matching feature, or if sorting is not possible.

## License

This project is released under the [MIT License](LICENSE).
