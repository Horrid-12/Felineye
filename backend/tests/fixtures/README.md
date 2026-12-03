# Identification test fixtures

Small, resized photographs used only by the real-provider regression tests. They
are not part of the production catalog and are not used to train or tune a model.

All source images are from Wikimedia Commons and remain under their original
licenses. They are redistributed here at reduced resolution for testing.

| File | Source | Author | License |
| --- | --- | --- | --- |
| `tiger.jpg` | [Bengal tiger (Panthera tigris tigris) female 3 crop.jpg](https://commons.wikimedia.org/wiki/File:Bengal_tiger_(Panthera_tigris_tigris)_female_3_crop.jpg) | Charles J. Sharp | CC BY-SA 4.0 |
| `ragdoll.jpg` | [Ragdoll from Gatil Ragbelas.jpg](https://commons.wikimedia.org/wiki/File:Ragdoll_from_Gatil_Ragbelas.jpg) | Simone Johnsson | CC BY-SA 2.0 |
| `chihuahua.jpg` | [Chihuahua1 bvdb.jpg](https://commons.wikimedia.org/wiki/File:Chihuahua1_bvdb.jpg) | Bonnie van den Born | CC BY-SA 3.0 |
| `crocodile.jpg` | [NileCrocodile.jpg](https://commons.wikimedia.org/wiki/File:NileCrocodile.jpg) | Dewet | CC BY-SA 2.0 |
| `serval.jpg` | [Serval (Leptailurus serval), parque nacional de Tarangire, Tanzania, 2024-05-25, DD 54.jpg](https://commons.wikimedia.org/wiki/File:Serval_(Leptailurus_serval),_parque_nacional_de_Tarangire,_Tanzania,_2024-05-25,_DD_54.jpg) | Diego Delso | CC BY-SA 4.0 |
| `british-shorthair.jpg` | [Jack Flash blue bicolour.jpg](https://commons.wikimedia.org/wiki/File:Jack_Flash_blue_bicolour.jpg) | Pamela Lanigan (Cuddleton) | CC BY-SA 3.0 |
| `domestic-shorthair.jpg` | [Domestic shorthair cat.jpg](https://commons.wikimedia.org/wiki/File:Domestic_shorthair_cat.jpg) | Jaredryandloneria | CC BY 1.0 |
| `melanistic-leopard.jpg` | [Black Panther Leopard (8454547687).jpg](https://commons.wikimedia.org/wiki/File:Black_Panther_Leopard_(8454547687).jpg) | shankar s. | CC BY 2.0 |
| `melanistic-jaguar.jpg` | [Black jaguar.jpg](https://commons.wikimedia.org/wiki/File:Black_jaguar.jpg) | Ron Singer (USFWS) | Public domain |
| `african-leopard.jpg` | [African Leopard Near Okevi Waterhole Etosha Namibia.jpg](https://commons.wikimedia.org/wiki/File:African_Leopard_Near_Okevi_Waterhole_Etosha_Namibia.jpg) | Axel Tschentscher | CC BY-SA 4.0 |
| `jaguar.jpg` | [7374 Pantanal jaguar JF.jpg](https://commons.wikimedia.org/wiki/File:7374_Pantanal_jaguar_JF.jpg) | Wolves201 (photo: Jan Fleischmann) | CC BY-SA 4.0 |
| `american-black-bear.jpg` | [American black bear (26905320846).jpg](https://commons.wikimedia.org/wiki/File:American_black_bear_(26905320846).jpg) | USFWS/Southeast (Tracey Rock) | Public domain |
| `chihuahua_with_crocodile.jpg` | Composite of `chihuahua.jpg` and `crocodile.jpg` | Composite for this test suite | CC BY-SA (inherits above) |

The melanistic and normally coloured big-cat fixtures guard the detection stage,
not species accuracy. `melanistic-leopard.jpg` is a known false negative: its
test is marked `xfail(strict=True)` so fixing the detector forces the marker to
be removed. Do not tune thresholds against these fixtures.


The composite is a deliberately adversarial non-feline image: a Chihuahua and a
crocodilian in one frame. It must never produce a serval or other wildcat
identification.
