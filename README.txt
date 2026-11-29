GROUP ESMIZZINGHOY – BUSINESS ANALYTICS FINAL DELIVERABLES

Included files
1. Group_Esmizzinghoy_Notebook.ipynb – EDA and analysis for Q1–Q7.
2. Group_Esmizzinghoy_Dashboard.py – interactive Plotly Dash dashboard.
3. Group_Esmizzinghoy_Dataset.csv – supplied 51,290-row dataset.
4. Group_Esmizzinghoy_Presentation.pptx – presentation deck.
5. Group_Esmizzinghoy_DataDictionary.docx – dataset documentation and business questions.

Run the notebook
- Keep the notebook and CSV in the same folder.
- Install the notebook dependencies if needed: pandas, numpy, matplotlib, seaborn, scipy, scikit-learn, statsmodels, plotly, nbformat.
- Open the notebook in Jupyter and run the cells from top to bottom.

Run the dashboard
- Keep the dashboard script and CSV in the same folder.
- Install: pip install pandas plotly dash
- Run: python Group_Esmizzinghoy_Dashboard.py
- Open the local address printed by Dash.

Important data limitations
- Order Date and Ship Date are corrupted in the supplied CSV; trend dates are reconstructed approximately from Year and weeknum.
- The supplied CSV does not include Returns or People tables.
- Return rates, regional manager analysis and actual shipping lead times cannot be calculated from this file.
