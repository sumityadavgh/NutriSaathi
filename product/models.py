from django.db import models


class Product(models.Model):   # one database table
    # details
    barcode = models.CharField(max_length=14, unique=True)   
    name = models.CharField(max_length=300)
    brand = models.CharField(max_length=300, blank=True)    
    image_url = models.URLField(max_length=600, blank=True)
    ingredients = models.TextField(blank=True)

    # recommendations
    category = models.CharField(max_length=200, blank=True, db_index=True)         
    parent_category = models.CharField(max_length=200, blank=True, db_index=True)  
    is_beverage = models.BooleanField(default=False)

    # scoring
    nutrition = models.JSONField(default=dict)    
    nutri_score = models.CharField(max_length=1, blank=True)        
    nutri_points = models.IntegerField(null=True, blank=True)       
    nova = models.IntegerField(null=True, blank=True)               
    general_score = models.IntegerField(null=True, blank=True)      

    # lists
    additives = models.JSONField(default=list, blank=True)
    labels = models.JSONField(default=list, blank=True)       
    allergens = models.JSONField(default=list, blank=True)
    traces = models.JSONField(default=list, blank=True)       
    diet_tags = models.JSONField(default=list, blank=True)    

    updated_at = models.DateTimeField(auto_now=True)          

    def __str__(self):          # how a product appears in admin
        return f"{self.name} ({self.barcode})"