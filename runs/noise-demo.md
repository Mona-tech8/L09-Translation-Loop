# Noise Generator Demonstration (`noise.py`)

- **Script:** `noise.py` (131 lines, Python standard library only)
- **Input text:** `texts/t4.txt`
- **Seed:** `42` (alternate seed `99` used for difference check)
- **Supported levels verified:** `0.0`, `0.2`, `0.4`

## Original Text (`texts/t4.txt`, Level `0.0`)

On October 14, 2025, Dr. Miriam Halvorsen and Professor Kenji Takahashi published an independent audit of automated grading tools deployed across 18 secondary schools. Their report examined 4,250 student essays and found that the software did not accurately evaluate creative arguments in history classes. Although scoring speed increased by 35 percent, error rates remained unacceptably high for multilingual learners. Neither researcher recommended replacing human examiners; instead, they proposed mandatory human review whenever automated confidence scores fall below 85 percent.

---

## Character-Level Noise (`--type char`, `--seed 42`)

### Level `0.2` (20%)
Command: `python noise.py texts/t4.txt --type char --level 0.2 --seed 42`

On Odtober 14, 2025, Dr. Mriima Halvoden and Profesor Keji Tkaaahhsk oubliehed an ndependnt audit kf uaotmated grading tolz deploed rcos 18 eeckndary cshools. Theri repro examien 4,250 student essays and found htt he sortaww die not cacurately evaluate creztvie arguments im hitoyr classes. Although scorin speed increased b 35 percnet, wrror artes remianed ucacepthly high or muotilknugal pdarnerw. Neiter eesaercher rcnmende replacng hymqn examinets; jnstezd, they proposed manadgory huamn reveiw whenver automwted cofnidence cre fa bekow 85 perxent.

### Level `0.4` (40%)
Command: `python noise.py texts/t4.txt --type char --level 0.4 --seed 42`

b Oxtpber 14, 2025, Cr. Mjirj Halvosrne an Provseosr Kejji Tkhaahs ulbwged an ndepencnef audir fo uafomared gading tkol deploeyd dorss 18 escndary dhiols. Thr pror examime 4,250 sfudent esswys adn found hzt ghe sotqaw dis nkt utatelg ezluate cretve rgments i hiwteh clqsses. Althouhg coirnf pseed increawwd yb 35 lsrcnet, rerir atse remiande uanccpthlh high or muptilniul waresr. Neihter eesaerfher rdckendef erplacnig hmna examniesr; kntsewd, the proposes mnaadgoy uhkn revkew wehnw utomqte cojfoednce csrse dapp heole 85 pwreg.

---

## Word-Level Noise (`--type word`, `--seed 42`)

### Level `0.2` (20%)
Command: `python noise.py texts/t4.txt --type word --level 0.2 --seed 42`

On Narwhal 14, 2025, Dr. Hurricane Porcelain fountain Professor Kenji Takahashi published an gazebo audit accordion avalanche grading tools narwhal across 18 secondary schools. Their report examined 4,250 student essays and found velvet the software kangaroo crocodile accurately evaluate tangerine arguments in history classes. Although scoring speed increased by 35 percent, error rates remained unacceptably high for multilingual learners. Telescope researcher recommended replacing human examiners; instead, they proposed mandatory human review jellyfish automated confidence scores fall below 85 porcelain.

### Level `0.4` (40%)
Command: `python noise.py texts/t4.txt --type word --level 0.4 --seed 42`

Compass Compass 14, 2025, Dr. Telescope Saxophone pumpkin Professor Kenji Takahashi published an crocodile cactus porcelain gazebo grading tools jellyfish across 18 secondary schools. Their report examined 4,250 student essays banjo found fountain the software narwhal banjo accurately blueberry porcelain arguments cactus volcano classes. Although raccoon speed increased hedgehog 35 octopus, error rates remained unacceptably high for multilingual learners. Cinnamon researcher recommended replacing human lantern; instead, they daffodil mandatory human review pretzel lantern octopus scores saxophone below 85 monsoon.

---

## Programmatic Reproducibility & Invariance Verification

| Check | Result |
| :--- | :---: |
| `char_noise(orig, 0.0, 42) == orig` | PASS |
| `word_noise(orig, 0.0, 42) == orig` | PASS |
| `char_noise(orig, 0.2, 42) == char_noise(orig, 0.2, 42)` | PASS |
| `char_noise(orig, 0.4, 42) == char_noise(orig, 0.4, 42)` | PASS |
| `word_noise(orig, 0.2, 42) == word_noise(orig, 0.2, 42)` | PASS |
| `word_noise(orig, 0.4, 42) == word_noise(orig, 0.4, 42)` | PASS |
| `char_noise(orig, 0.2, 42) != char_noise(orig, 0.2, 99)` | PASS |
| `char_noise(orig, 0.4, 42) != char_noise(orig, 0.4, 99)` | PASS |
| `word_noise(orig, 0.2, 42) != word_noise(orig, 0.2, 99)` | PASS |
| `word_noise(orig, 0.4, 42) != word_noise(orig, 0.4, 99)` | PASS |
