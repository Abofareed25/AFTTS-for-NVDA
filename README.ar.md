# AF TTS for NVDA

أفضل نطق مفتوح المصدر لـ NVDA — كل النطق مفتوح المصدر في مكان واحد.

[English](README.md) | **العربية**

AF TTS محرّك نطق لقارئ الشاشة NVDA بالعربية والإنجليزية. يُثبَّت كمُركِّب نطق حقيقي داخل NVDA، فكل مكان يتكلم فيه NVDA يستخدمه، ويجمع محركات النطق مفتوحة المصدر وأصواتها في مكان واحد خلف قائمة أصوات واحدة.

**مكان واحد للمحركات المفتوحة.** بدل تثبيت إضافة منفصلة لكل محرك ولكل صوت، تجدها كلها خلف مُركِّب واحد: قائمة أصوات واحدة، ومجموعة واحدة من قواعد قراءة العربية، والمُركِّبات المثبَّتة في NVDA في متناول يدك من المكان نفسه.

من صنع **أبو فريد**.

- NVDA 2026.1 وما بعده، على ويندوز
- العربية والإنجليزية، مع صوت أونلاين اختياري ([Gemini](https://ai.google.dev/gemini-api/docs/speech-generation)) إن أضفت مفتاحك الخاص
- كل صوت قابل للتنزيل يُجلب من داخل الإضافة، صوتًا صوتًا، من الناشر الذي صنعه

## ما هي فائدته

**صوت المستخدم اليومي لقارئ الشاشة.** كل شيء مبني لـ NVDA: قائمة الأصوات سطر لكل صوت، والمرشّحات مسمّاة، وكل إجراء يعلن ما فعله.

**العربية والإنجليزية في مُركِّب واحد.** تختار الصوت العربي والصوت الإنجليزي مرة واحدة، فينتقل AF TTS بينهما بنفسه داخل الجملة الواحدة، فالسطر الذي يخلط اللغتين يُقرأ بالصوت الصحيح دون تغيير إعدادات.

**قراءة العربية كما يجب.** تحمل الإضافة قواعد قراءتها بدل تسليم النص الخام للصوت: الأعداد والتواريخ والأوقات والأسعار والعملات، وحركات التشكيل من برق، أو من راوي، أو من قاعدة مدمجة، أو من الاثنين معًا.

**المحركات الموجودة في NVDA أصلًا.** تُعرض مُركِّبات النطق المثبَّتة في NVDA بجانب أصوات AF TTS، فالصوت الذي تستخدمه الآن في متناولك من القائمة نفسها.

**بلا إنترنت في الأصل.** بعد تنزيل الصوت يعمل بلا شبكة إطلاقًا. لا يُرسَل شيء إلى أي مكان إلا إذا اخترت الصوت الأونلاين وأضفت مفتاحك.

## طرق الكلام

- **المحركات المدمجة**، وأصواتها تُنزَّل من داخل الإضافة من ناشريها وتُستخدم بلا إنترنت.
- **المُركِّبات المثبَّتة في NVDA**، تُعرض وتُستخدم بجانب أصوات الإضافة.
- **حزم الأصوات**، تُستورد من ملف zip وتُصدَّر إليه، وتبقى خارج الإضافة فتبقى بعد التحديث.
- **الوضع الأونلاين.** أضف مفتاح Gemini الخاص بك فيتكلم الصوت الأونلاين به. لا مفتاح مرفق ولا حاجة إلى مفتاح للأصوات العاملة بلا إنترنت.

## صفحات الأصوات

أدوات، AF TTS تفتح تنزيل الأصوات وإدارة الأصوات. في الصفحتين مربع بحث ومرشّحات للمحرك واللغة والجودة، وقائمة بمربعات تحديد حيث المسافة تحدد الصوت و«تحديد الكل» يحدد القائمة، وزر «استمع إلى هذا الصوت» على كل صوت، ومربع تفاصيل يعرض لغة الصوت ومحركه وترخيصه وحجمه وملاحظة الناشر نفسه. كل صوت يُنزَّل ويُسمَع ويُحذف لحاله.

## المحركات ومصادرها

| المحرك | اللغات | المصدر |
| --- | --- | --- |
| [Fasih](https://github.com/riadassoum/Fasih) و[RHVoice](https://github.com/RHVoice/RHVoice) | العربية، الإنجليزية | [riadassoum/Fasih](https://github.com/riadassoum/Fasih)، [RHVoice/RHVoice](https://github.com/RHVoice/RHVoice) |
| [Piper](https://github.com/rhasspy/piper) | العربية، الإنجليزية | [rhasspy/piper](https://github.com/rhasspy/piper) |
| [Kokoro](https://github.com/hexgrad/kokoro) | الإنجليزية | [hexgrad/kokoro](https://github.com/hexgrad/kokoro) |
| [KittenTTS](https://github.com/KittenML/KittenTTS) | الإنجليزية | [KittenML/KittenTTS](https://github.com/KittenML/KittenTTS) |
| [Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS) | الإنجليزية | [shivammehta25/Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS) |
| [Supertonic](https://github.com/Supertone-Inc/supertonic) | العربية، الإنجليزية | [Supertone-Inc/supertonic](https://github.com/Supertone-Inc/supertonic) |
| [PocketTTS](https://github.com/kyutai-labs/pocket-tts) | الإنجليزية | [kyutai-labs/pocket-tts](https://github.com/kyutai-labs/pocket-tts) |
| [Nabra](https://github.com/PlanetBlindTech) | العربية | [PlanetBlindTech](https://github.com/PlanetBlindTech) |
| [TinyVoca](https://github.com/riadassoum/Fasih) | العربية (بقواعد اللهجات المصرية والشامية والسعودية)، الإنجليزية | نماذج tiny-voca التي يحملها [فصيح](https://github.com/riadassoum/Fasih) |
| [Phonon](https://github.com/OnjLouis/phononNVDA) | العربية، الإنجليزية | [OnjLouis/phononNVDA](https://github.com/OnjLouis/phononNVDA)، ونموذج [Gradium](https://huggingface.co/gradium/phonon-40m-multilingual) |
| [Cadence Pulse](https://github.com/notex29/cadence-pulse-android-sdk) | العربية، الإنجليزية | [notex29](https://github.com/notex29/cadence-pulse-android-sdk)، يُستعمل مع نسبه إلى صاحبه |
| [MMS](https://huggingface.co/facebook/mms-tts-ara) | العربية | [facebook/mms-tts-ara](https://huggingface.co/facebook/mms-tts-ara)، محوَّل إلى ONNX بواسطة هذا المشروع |
| [Gemini](https://ai.google.dev/gemini-api/docs/speech-generation) | العربية، الإنجليزية | أونلاين، بمفتاحك الخاص |

الأصوات نفسها ينشرها أصحاب هذه المشاريع. لا تُضمّن AF TTS هذه الأصوات: كل صوت تنزّله أنت من ناشره، تحت ترخيص ذلك الناشر، والترخيص معروض في سطر الصوت نفسه.

## الشيفرة

- `addon/synthDrivers/aftts/` هو المُركِّب: كتالوج الأصوات، وتنزيل الأصوات وتخزينها، والمحركات العصبية، ومحرك RHVoice وفصيح، وواجهتا النص العربية والإنجليزية، والصوت الأونلاين، ونافذة الإعدادات وصفحات الأصوات.
- `addon/globalPlugins/afttsPlugin.py` هي قائمة NVDA.
- `addon/locale/` فيه الترجمة العربية.
- `tools/` تبني كتالوجات الترجمة والعينات.

## البناء

الإضافة مجلد NVDA عادي. لبناء الحزمة شغّل `bash build.sh` في جذر المشروع، والناتج `dist/AF TTS <version>.nvda-addon`. العينات المرفقة معها تُصنع بـ `tools/make_pack_samples.py` من مقطع كل ناشر نفسه.

## التراخيص

الإضافة بترخيص GPL-3.0. المكوّنات التي تحملها تُبقي تراخيصها، وهي مسرودة في `NOTICE.txt` داخل الإضافة: فصيح ومجموعة نطقه (GPL-3.0، رياض أسوم)، وRHVoice (GPL-2.0)، وبرق وقاموسه (GPL-3.0، كوكب المكفوفين التقني)، وSyntherceptor (GPL-2.0، جيمس تيه)، ووقت تشغيل sherpa-onnx (Apache-2.0). صوت ميتا MMS العربي بترخيص CC BY-NC 4.0، وليس جزءًا من الحزمة، ويُنزَّل على حدة مع نسبه إلى ميتا وقيد الاستعمال غير التجاري. ومحرّك Cadence Pulse ملكي لكنه مجاني الاستعمال مع النسب إلى صاحبه، ولا يُحمل داخل الحزمة. ونماذج Phonon بترخيص CC BY-NC 4.0 من Gradium، ونماذج TinyVoca بترخيص Apache-2.0، وكلها تُنزَّل عند الطلب.

## شكرًا

شكرًا لكل مشروع وكل شخص، أصواتهم وشيفرتهم جعلت هذه الإضافة ممكنة:

- [**كوكب المكفوفين التقني**](https://github.com/PlanetBlindTech) على [برق](https://github.com/PlanetBlindTech/barq) لتشكيل العربية، وعلى الأصوات العربية التي يدرّبونها، وعلى نسخة أندرويد من فصيح التي تعلّمنا منها.
- [**رياض أسوم**](https://github.com/riadassoum) على [فصيح](https://github.com/riadassoum/Fasih) ومجموعة نطقه وأصواته العربية.
- [**مشروع RHVoice**](https://github.com/RHVoice/RHVoice) وكل من سجّل صوتًا له، على المحرك الذي بُني عليه فصيح.
- [**k2-fsa**](https://github.com/k2-fsa/sherpa-onnx) على sherpa-onnx وإصدارات أصواته، و[**مايكروسوفت**](https://github.com/microsoft/onnxruntime) على ONNX Runtime.
- [**rhasspy ومشروع Piper**](https://huggingface.co/rhasspy/piper-voices) على أصوات Piper وتسجيلاتها.
- [**hexgrad**](https://huggingface.co/hexgrad/Kokoro-82M) على Kokoro، و[**KittenML**](https://github.com/KittenML/KittenTTS) على Kitten TTS، و[**shivammehta25**](https://github.com/shivammehta25/Matcha-TTS) على Matcha TTS، و[**coqui-ai**](https://github.com/coqui-ai/TTS) على Coqui TTS.
- [**ميتا**](https://huggingface.co/facebook/mms-tts-ara) على صوت MMS العربي، و[**kyutai**](https://github.com/kyutai-labs/pocket-tts) على PocketTTS.
- [**oddadmix**](https://huggingface.co/oddadmix/Nabra-82M-v0.1) على صوت Nabra، و[**Supertone**](https://huggingface.co/Supertone/supertonic-3) على Supertonic.
- [**Muhammed Nazeem**](https://huggingface.co/MuhammedNazeem) على نماذج tiny-voca التي يقوم عليها محرّك TinyVoca.
- [**OnjLouis**](https://github.com/OnjLouis/phononNVDA) على محرّك Phonon وحزم لغاته، و[**Gradium**](https://huggingface.co/gradium/phonon-40m-multilingual) على نموذج Phonon وأصواته.
- [**Zakaria Belhadi (Notex29)**](https://github.com/notex29/cadence-pulse-android-sdk) على محرّك Cadence Pulse وأصواته.
- [**جيمس تيه**](https://github.com/jcsteh/syntherceptor) على Syntherceptor، الذي يصل هذه الأصوات بالبرامج الأخرى.
- [**جوجل**](https://ai.google.dev/gemini-api/docs/speech-generation) على خدمة Gemini للنطق، التي يستخدمها الأصوات الأونلاين بمفتاحك الخاص.
- [**NVDA**](https://github.com/nvaccess/nvda) على قارئ الشاشة الذي تعيش فيه هذه الإضافة، ولكل من يجرّب ويبلّغ، وخاصة مستخدمي قارئات الشاشة الذين جعلوا التفاصيل تهم.

لولا هؤلاء لما وُجد شيء من هذا.
