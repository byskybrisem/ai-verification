STATES = {'VERIFIED', 'CONTRADICTED', 'INCOMPLETE', 'UNVERIFIED'}


def finding(claim, status, evidence, reason, fix=None, limit='Yalnız verilen kayıt kapsamında.'):
    if status not in STATES:
        raise ValueError('Karar geçersiz')
    return dict(claim=claim, status=status, evidence=evidence, reason=reason,
                fix=fix, limit=limit)
