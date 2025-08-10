# author_elements = soup.select("span.popper-window > span:first-of-type")
#         affiliation_elements = soup.select("span.popper-window p:first-of-type") 
        
#         author_info_list = []
#         for i, author_elem in enumerate(author_elements):
#             author_name = author_elem.get_text().strip().replace('\n', ' ')
            
#             if i < len(affiliation_elements):
#                 affiliation = affiliation_elements[i].get_text().strip().replace('\n', ' ')
#                 author_info = f"{author_name}; {affiliation}"
#             else:
#                 author_info = author_name
            
#             author_info_list.append(author_info)
        
#         author_info = ", ".join(author_info_list)
#         if not author_info:
#             missing_fields['author_info'] = 'Missing' 