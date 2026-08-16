class ConfidenceEngine:
    def calculate(self, trend, momentum, structure=None):
        score = 0
        
        score += trend.get("score", 0)
        score += momentum.get("score", 0)
        
        if structure:
            score += structure.get("score", 0)
            
        # Ensure confidence score stays between 0 and 100
        return max(0, min(score, 100))