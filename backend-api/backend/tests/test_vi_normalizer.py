from ml.vi_normalizer import VietnameseNormalizer


def normalizer():
    return VietnameseNormalizer(rules=[
        {'source':['ko'],'target':['không']},
        {'source':['đc'],'target':['được']},
        {'source':['a'],'target':['anh']},
        {'source':['sp'],'target':['sư','phạm']},
    ])


def test_commerce_domain_does_not_rewrite_product_as_teacher_training():
    assert normalizer().normalize('sp này ko đẹp',domain='commerce') == 'sản phẩm này không đẹp'
    assert normalizer().normalize('sp',domain='general') == 'sp'


def test_english_is_preserved_and_ambiguous_single_letters_are_not_guessed():
    text='A good product, works well!'
    assert normalizer().normalize(text,language='en',domain='commerce') == text
    assert normalizer().normalize('a nhận đc rồi') == 'a nhận được rồi'


def test_normalization_does_not_create_a_spam_score_or_modify_source():
    text='mình đc tặng quà, ko mất tiền'
    output=normalizer().normalize(text,domain='commerce')
    assert output=='mình được tặng quà, không mất tiền'
    assert text=='mình đc tặng quà, ko mất tiền'
    assert isinstance(output,str)
