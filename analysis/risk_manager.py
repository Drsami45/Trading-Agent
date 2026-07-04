def calculate_position_size(capital: float, risk_pct: float,
                                entry: float, stop_loss: float) -> dict:
    risk_amount    = capital * risk_pct
    risk_per_share = abs(entry - stop_loss)
    shares         = int(risk_amount / risk_per_share) if risk_per_share > 0 else 0
    return {
        "shares":         shares,
        "total_cost":     round(shares * entry, 2),
        "risk_amount":    round(risk_amount, 2),
        "risk_per_share": round(risk_per_share, 2),
        "entry":          entry,
        "stop_loss":      stop_loss,
    }