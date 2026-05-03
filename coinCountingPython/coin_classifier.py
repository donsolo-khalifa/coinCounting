import json

class CoinClassifier:
    def __init__(self, json_path="coins.json", tolerance=200):
        with open(json_path) as f:
            self.coins = json.load(f)
        self.tolerance = tolerance

    def classify(self, diameter_mm):
        best_match = None
        min_diff = float('inf')

        for currency, coins in self.coins.items():
            for coin in coins:
                diff = abs(diameter_mm - coin["area_pixels"])

                if diff < min_diff and diff < self.tolerance:
                    min_diff = diff
                    best_match = {
                        "currency": currency,
                        "name": coin["name"],
                        "value": coin["value"]
                    }

        return best_match