"""Composition root: the only place where repositories and services are wired together."""
from business.auth_service import AuthService
from business.cart_service import CartService
from business.delivery_service import DeliveryService
from business.menu_service import MenuService
from business.order_service import OrderService
from business.restaurant_service import RestaurantService
from data_access.delivery_repository import DeliveryRepository
from data_access.menu_repository import MenuRepository
from data_access.order_repository import OrderRepository
from data_access.restaurant_repository import RestaurantRepository
from data_access.user_repository import UserRepository


class ServiceContainer:
    def __init__(self, db, timezone="UTC"):
        self.db = db
        self.users_repo = UserRepository(db)
        self.restaurants_repo = RestaurantRepository(db)
        menu_repo = MenuRepository(db)
        order_repo = OrderRepository(db)
        delivery_repo = DeliveryRepository(db)

        self.auth = AuthService(self.users_repo)
        self.restaurants = RestaurantService(self.restaurants_repo)
        self.menu = MenuService(menu_repo, self.restaurants_repo)
        self.carts = CartService(menu_repo, self.restaurants_repo)
        self.orders = OrderService(db, order_repo, delivery_repo, self.carts, timezone)
        self.delivery = DeliveryService(db, order_repo, delivery_repo, self.orders)
