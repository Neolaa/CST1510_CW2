class dataAnalyser:
    def __init__(self, dataframe):
        """Initialises the analyser with a copy of the DataFrame"""
        self.df = dataframe.copy()
    
    def calculate_by_category(self, category, column, calculation):
        """Calculates a selected statistic and returns the category with its value"""

        # Grouping the rows by category, then picking the calculation to run on each group
        grouped = self.df.groupby(category)[column]
        if calculation == "Highest Average" or calculation == "Lowest Average":
            results = grouped.mean()

        elif calculation == "Highest Total" or calculation == "Lowest Total":
            results = grouped.sum()

        elif calculation == "Highest":
            results = grouped.max()

        elif calculation == "Lowest":
            results = grouped.min()

        else:
            return None, None     # unknown calculation name

        if results.empty:
            return None, None

        if calculation in ["Lowest", "Lowest Average", "Lowest Total"]:
            selected_category = results.idxmin()
        else:
            selected_category = results.idxmax()
        selected_value = results[selected_category]
        return selected_category, selected_value
      


    
