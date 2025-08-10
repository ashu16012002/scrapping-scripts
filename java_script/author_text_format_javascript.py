from selenium.webdriver.common.by import By
def get_author_text_with_spaced_sup(element, add_after_space=False):
    try:
        if not element:
            return ""
        
        # Get all sup elements within the element
        sup_elements = element.find_elements(By.XPATH, ".//sup")
        
        # Add space before sup text and optionally after
        for sup in sup_elements:
            # Execute JavaScript to add space before the sup content and optionally after
            if add_after_space:
                script = """
                var sup = arguments[0];
                sup.innerHTML = ' ' + sup.innerHTML + ' ';
                """
            else:
                script = """
                var sup = arguments[0];
                sup.innerHTML = ' ' + sup.innerHTML;
                """
            driver = element.parent
            driver.execute_script(script, sup)
            
        return element.text.strip().replace("\n", " ").replace("\r", " ")
    except:
        print("not work")











# better version with before in author and after in affilition
def get_author_text_with_spaced_sup(element, add_after_space=True):
    try:
        if not element:
            return ""
        
        # Get all sup elements within the element
        sup_elements = element.find_elements(By.XPATH, ".//sup")
        
        # Add space before sup text and optionally after
        for sup in sup_elements:
            # Execute JavaScript to add space before the sup content and optionally after
            if add_after_space:
                script = """
                var sup = arguments[0];
                sup.innerHTML = ' ' + sup.innerHTML + ' ';
                """
            else:
                script = """
                var sup = arguments[0];
                sup.innerHTML = ' ' + sup.innerHTML;
                """
            driver = element.parent
            driver.execute_script(script, sup)
            
        return element.text.strip().replace("\n", " ").replace("\r", " ")
    except:
        print("not work") 