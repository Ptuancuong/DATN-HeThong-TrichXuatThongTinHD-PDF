"""M4: kết hợp luật (M1b) + ràng buộc kế toán + LLM (M2)."""
from src.methods.hybrid.extractor import CachedLLM, Hybrid, merge, route_issues

__all__ = ["CachedLLM", "Hybrid", "merge", "route_issues"]
