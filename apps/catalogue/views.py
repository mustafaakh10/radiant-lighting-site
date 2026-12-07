import json
from urllib.parse import quote

from django.db.models import Prefetch, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.core.models import SiteContent

from .families import PRODUCT_FAMILIES
from .models import Application, Category, Finish, Product, Promo, ProductVariant

SORTS = [("featured", "Featured"), ("new", "Newest"), ("name", "Name A–Z")]


def published():
    return (Product.objects.filter(is_published=True)
            .select_related("product_type__category", "cutout")
            .prefetch_related(Prefetch("variants", queryset=ProductVariant.objects.select_related("finish")),
                              "applications", "finishes", "colour_temperatures"))


def wa_link(number, text):
    return f"https://wa.me/{number}?text={quote(text)}"


def _facts(p):
    return {
        "category": {p.product_type.category.slug},
        "type": {p.product_type.slug},
        "location": {p.location},
        "space": {a.slug for a in p.applications.all()},
        "cct": {c.slug for c in p.colour_temperatures.all()},
        "finish": {str(f.pk) for f in p.finishes.all()},
    }


def _matches(facts, sel):
    for group, chosen in sel.items():
        if not chosen:
            continue
        if group == "category":
            if not (facts["category"] & chosen or facts["type"] & sel.get("type", set())):
                return False
        elif group == "type":
            if sel.get("category") and (facts["category"] & sel["category"]):
                continue
            if not facts["type"] & chosen:
                return False
        elif not facts[group] & chosen:
            return False
    return True


def catalogue(request, category=None, space=None, preset=None, family=None):
    groups = ["category", "type", "location", "space", "cct", "finish"]
    query_filters = [(group, value) for group in groups for value in request.GET.getlist(group)]
    sel = {group: set(request.GET.getlist(group)) for group in groups}
    sort = request.GET.get("sort", "new" if preset == "new" else "featured")
    if sort not in dict(SORTS):
        sort = "featured"
    if category:
        get_object_or_404(Category, slug=category)
        sel["category"].add(category)
    if space:
        get_object_or_404(Application, slug=space)
        sel["space"].add(space)
    if preset == "outdoor":
        sel["location"].add(Product.OUTDOOR)

    queryset = published()
    family_title = None
    if family is not None:
        if family not in PRODUCT_FAMILIES:
            raise Http404
        family_title, family_filter = PRODUCT_FAMILIES[family]
        queryset = queryset.filter(family_filter)
    products = list(queryset)
    active = sum(len(values) for values in sel.values())
    shown = [p for p in products if _matches(_facts(p), sel)] if active else products.copy()
    if sort == "name":
        shown.sort(key=lambda p: p.name.lower())
    elif sort == "new":
        shown.sort(key=lambda p: not p.is_new)
    elif family == "track-lights" or category == "track-lights":
        shown.sort(key=lambda p: p.product_type.slug == "track-rails")

    cells = [{"product": p} for p in shown]
    if family is None and active == 0 and sort == "featured":
        for promo in Promo.objects.select_related("product__cutout", "category__cutout", "photo").order_by("-position"):
            cells.insert(min(promo.position, len(cells)), {"promo": promo})

    title = "All products"
    if active == 1:
        if sel["category"]:
            title = Category.objects.filter(slug__in=sel["category"]).values_list("name", flat=True).first() or title
        elif sel["space"]:
            space_label = Application.objects.filter(slug__in=sel["space"]).values_list("name", flat=True).first()
            if space_label:
                title = "Lighting for " + space_label.lower()
        elif sel["location"]:
            title = "Outdoor lighting" if Product.OUTDOOR in sel["location"] else "Indoor lighting"
    if preset == "new":
        title = "New in"
    if family_title:
        title = family_title

    guides = []
    if category:
        from apps.guides.models import Guide
        guides = list(Guide.objects.filter(is_published=True, products__product_type__category__slug=category).select_related("cover").distinct()[:3])
    return render(request, "catalogue/catalogue.html", {
        "guides": guides, "title": title, "cells": cells, "count": len(shown), "total": len(products),
        "query_filters": query_filters, "show_family_links": not any((category, space, preset, family)), "sort": sort, "sorts": SORTS, "action": request.path,
        "empty_family": family is not None and not products,
    })


def _img(image, spec):
    return image.get_rendition(spec).url if image else ""


def product(request, category, slug):
    if category == "magnetic-track-lights" and slug == "magnetic-light-driver-200w":
        return redirect("catalogue:product", category, "magnetic-light-driver-100w", permanent=True)
    if category == "spike-lights" and slug in {"flash-axe-spike-light-12w", "flash-axe-spike-light-20w"}:
        return redirect("catalogue:product", category, "flash-axe-spike-light-7w", permanent=True)
    p = get_object_or_404(published(), slug=slug)
    if p.category.slug != category:
        raise Http404
    site = SiteContent.load(request_or_site=request)

    labels, by_label = [], {}
    default = None
    for v in p.variants.all():
        if v.label not in by_label:
            labels.append(v.label)
            by_label[v.label] = {"label": v.label, "details": v.details, "model": v.model_no, "finishes": [],
                                 "image": _img(v.image, "max-1200x1200|format-webp") if v.image else ""}
        entry = by_label[v.label]
        if v.finish:
            if v.finish.name not in entry["finishes"]:
                entry["finishes"].append(v.finish.name)
        if v.is_default and default is None:
            default = len(labels) - 1
    variants = [by_label[l] for l in labels]
    options = [{"name": o.name, "values": o.value_list(), "only": o.only_list()} for o in p.options.all()]
    swatches = {f.name: f.swatch for f in Finish.objects.all()}

    gallery = list(p.gallery.select_related("image", "finish"))
    gallery_primary = bool(gallery and gallery[0].image_id == p.cutout_id)
    gallery_pics = []
    for photo in gallery:
        wide_track_photo = p.product_type.slug == "magnetic-fixtures" and photo.image.width > photo.image.height
        product_hero = p.slug == "flash-axe-spike-light-7w"
        fit = "max" if wide_track_photo or (product_hero and photo.image_id == p.cutout_id) or (gallery_primary and photo.kind == "detail") else "fill"
        size = 1200 if gallery_primary else 1600
        gallery_pics.append({
            "kind": photo.kind if wide_track_photo or fit == "fill" else "cut",
            "src": _img(photo.image, f"{fit}-{size}x{size}|format-webp"),
            "thumb": _img(photo.image, f"{fit}-200x200|format-webp"),
            "finish": photo.finish.name if photo.finish else "",
        })
    pics = gallery_pics if gallery_primary else []
    if p.cutout and not gallery_primary:
        pics.append({"kind": "cut", "src": _img(p.cutout, "max-1200x1200|format-webp"), "thumb": _img(p.cutout, "max-200x200|format-webp")})
    for v in p.variants.all():
        if v.image and v.image_id != p.cutout_id:
            src = _img(v.image, "max-1200x1200|format-webp")
            if all(x["src"] != src for x in pics):
                pics.append({"kind": "cut", "src": src, "thumb": _img(v.image, "max-200x200|format-webp"), "variant": v.label})
    if not gallery_primary:
        pics.extend(gallery_pics)

    first = variants[default or 0] if variants else None
    fixed_finishes = [finish.name for finish in p.finishes.all()]
    default_finish = next(iter(first["finishes"]), "") if first else ""
    if not default_finish and len(fixed_finishes) == 1:
        default_finish = fixed_finishes[0]
    for i, pic in enumerate(pics):
        if default_finish and pic.get("finish") == default_finish:
            pics.insert(0, pics.pop(i))
            break

    related = [x for x in published().filter(product_type__category=p.category).exclude(pk=p.pk)]
    related += [x for x in published().exclude(product_type__category=p.category).filter(applications__in=p.applications.all()).distinct() if x.cutout][: max(0, 8 - len(related))]

    data = {"name": p.name, "typeName": p.product_type.name, "variantLabel": p.variant_label, "variants": variants, "options": options, "default": default or 0,
            "swatches": swatches, "pics": pics, "wa": site.whatsapp, "fixedFinishes": fixed_finishes, "defaultFinish": default_finish}
    jsonld = {"@context": "https://schema.org", "@type": "Product", "name": p.name, "description": p.seo_description or p.description,
              "category": p.category.name, "brand": {"@type": "Brand", "name": "Radiant Lighting"},
              "image": [request.build_absolute_uri(x["src"]) for x in pics[:3]],
              "sku": next((v["model"] for v in variants if v["model"]), p.slug)}
    design_inquiry = p.category.slug == "stretch-ceilings" and p.slug == "stretch-ceiling"
    data["designInquiry"] = design_inquiry
    message = f"Hello Radiant Lighting, I'd like to inquire about {p.name}."
    if design_inquiry:
        message += f"\nLight colour: {first['label'] if first else ''}\nCeiling dimensions and shape: "
    whatsapp = wa_link(site.whatsapp, message)
    return render(request, "catalogue/product.html", {
        "p": p, "data": data, "jsonld": json.dumps(jsonld, ensure_ascii=False), "related": related[:8],
        "first": first, "pics": pics, "wa_order": whatsapp,
        "wa_datasheet": wa_link(site.whatsapp, f"Hello Radiant Lighting, please send the datasheet for {p.name}."),
        "wa_ies": wa_link(site.whatsapp, f"Hello Radiant Lighting, please send the IES file for {p.name}."),
    })


def _search(q):
    q = (q or "").strip()
    if not q:
        return Product.objects.none()
    cond = Q()
    for word in q.split():
        cond &= (Q(name__icontains=word) | Q(short__icontains=word) | Q(description__icontains=word)
                 | Q(product_type__name__icontains=word) | Q(variants__label__icontains=word) | Q(variants__details__icontains=word))
    return published().filter(cond).distinct()


def search(request):
    q = request.GET.get("q", "")
    return render(request, "catalogue/search.html", {"q": q, "results": list(_search(q))})


def suggest(request):
    q = request.GET.get("q", "")
    qs = _search(q)[:9] if q.strip() else published().filter(is_new=True)[:9]
    return JsonResponse({"results": [{"name": p.name, "short": p.short, "url": p.get_absolute_url(),
                                      "thumb": _img(p.cutout, "max-120x120|format-webp")} for p in qs]})
