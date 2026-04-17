from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from orders.models import Order
from products.models import Product


class Command(BaseCommand):
    help = 'Создание ролей manager и client с правами'

    def handle(self, *args, **options):
        manager_group, created = Group.objects.get_or_create(name='manager')
        if created:
            self.stdout.write('Создана группа manager')
        
        client_group, created = Group.objects.get_or_create(name='client')
        if created:
            self.stdout.write('Создана группа client')
        
        order_content_type = ContentType.objects.get_for_model(Order)
        product_content_type = ContentType.objects.get_for_model(Product)
        
        manager_permissions = [
            Permission.objects.get(codename='view_order', content_type=order_content_type),
            Permission.objects.get(codename='change_order', content_type=order_content_type),
            Permission.objects.get(codename='view_product', content_type=product_content_type),
        ]
        manager_group.permissions.set(manager_permissions)
        
        client_permissions = [
            Permission.objects.get(codename='view_product', content_type=product_content_type),
            Permission.objects.get(codename='add_order', content_type=order_content_type),
            Permission.objects.get(codename='view_order', content_type=order_content_type),
        ]
        client_group.permissions.set(client_permissions)
        
        self.stdout.write(self.style.SUCCESS('Роли успешно созданы'))