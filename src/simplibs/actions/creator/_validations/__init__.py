from .raise_action_instance_error import raise_action_instance_error
from .raise_check_return_without_validations import raise_check_return_without_validations
from .raise_reserved_param_name import raise_reserved_param_name
from .raise_unresolvable_annotation import raise_unresolvable_annotation
from .validate_param_names import validate_param_names
from .validate_param_kinds import validate_param_kinds
from .validate_params_annotations import validate_params_annotations
from .validate_return_annotations import validate_return_annotations
from .raise_unreadable_signature import raise_unreadable_signature
from .raise_exception_without_effect import raise_exception_without_effect
from .raise_empty_exception_tuple import raise_empty_exception_tuple
from .raise_validate_call_without_validations import raise_validate_call_without_validations
from .raise_async_generator import raise_async_generator
from .raise_option_on_action_class import raise_option_on_action_class


_DESIGN_NOTES = """
# Action Factory Validations Sub-Package

## Purpose
Provides structural and signature validation helpers used during `create_action` class
synthesis. Guarantees that wrapped functions conform to parameter kind limits and feature
explicit, validatable type annotations.

## Internal Components Registry

| Component                                 | Type     | Description                                                                     |
| :---------------------------------------- | :------- | :------------------------------------------------------------------------------ |
| `raise_option_on_action_class` | Function | The ACTIONS_CREATOR_OPTION_ON_ACTION_CLASS_ERROR card. |
| `raise_async_generator` | Function | The ACTIONS_CREATOR_ASYNC_GENERATOR_ERROR card. |
| `raise_action_instance_error`             | Function | Emits structured `ParamError` when an already instantiated Action is passed.    |
| `validate_param_kinds`                    | Function | Ensures signatures do not use unsupported kinds (*args, **kwargs, /).          |
| `validate_params_annotations`             | Function | Validates presence and rule compatibility of parameter type annotations.        |
| `validate_return_annotations`             | Function | Validates presence and rule compatibility of return type annotations.           |
| `_verify_type_is_validatable` | Function | Refuses an annotation that cannot be validated. |
| `raise_validate_call_without_validations` | Function | The card for a `@validate_call` that would be discarded. |
| `raise_empty_exception_tuple` | Function | The card for `exception=()`. |
| `raise_exception_without_effect` | Function | The card for an `exception=` that could never be used. |
| `raise_check_return_without_validations` | Function | The card for `check_return` without validations. |
| `raise_reserved_param_name` | Function | The card for a parameter name the class needs. |
| `raise_unreadable_signature` | Function | The card for a callable with no readable signature. |
| `raise_unresolvable_annotation` | Function | The card for an annotation that cannot be evaluated. |
| `validate_param_names` | Function | Refuses reserved parameter names. |
"""