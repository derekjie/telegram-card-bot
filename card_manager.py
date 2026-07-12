import uuid
from database import Database
from typing import List, Tuple

class CardManager:
    """卡密管理"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def add_card(self, card_key: str, price: float) -> Tuple[bool, str]:
        """添加单个卡密"""
        if self.db.add_card(card_key, price):
            return True, "卡密添加成功"
        else:
            return False, "卡密已存在或添加失败"
    
    def add_cards_batch(self, cards: List[Tuple[str, float]]) -> Tuple[int, int]:
        """批量添加卡密"""
        success = 0
        failed = 0
        
        for card_key, price in cards:
            if self.db.add_card(card_key, price):
                success += 1
            else:
                failed += 1
        
        return success, failed
    
    def get_card_for_purchase(self, price: float) -> str:
        """为购买获取卡密"""
        return self.db.get_available_card(price)
    
    def mark_sold(self, card_key: str, user_id: int):
        """标记卡密已售"""
        self.db.mark_card_sold(card_key, user_id)
    
    def get_status(self) -> dict:
        """获取卡密状态"""
        return self.db.get_cards_status()
    
    def get_all_unsold(self) -> List[dict]:
        """获取所有未售卡密"""
        cards = self.db.get_all_unsold_cards()
        return [
            {'id': card[0], 'key': card[1], 'price': card[2]}
            for card in cards
        ]
    
    def delete_card(self, card_id: int) -> bool:
        """删除卡密"""
        return self.db.delete_card(card_id)
    
    def export_cards(self, price: float = None) -> str:
        """导出卡密"""
        cards = self.db.get_all_unsold_cards()
        if price:
            cards = [c for c in cards if c[2] == price]
        
        return '\n'.join([f"{c[1]} (¥{c[2]})" for c in cards])